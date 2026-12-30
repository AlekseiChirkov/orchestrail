#!/usr/bin/env python3
"""Run one explicit pass that turns retained finish evidence into registered events.

A pass starts only with a private policy file in which the owner enabled the observer and
confirmed the retention of the evidence. It verifies the closures of the policy, the saved
responses and the hints, registers every verified proof, recovers expired leases and stores the
triage of the assignment roster. It starts, repeats and completes no finalization. Evidence that
proves nothing stays in the result with its reason, so a gap is visible in every pass.

The policy is read again before each stored change. If its bytes changed, the pass ends as
`inconclusive`, and what it stored before stays. An interrupted pass is repeated as a whole.
Each change takes a fresh time directly before it.

Every command prints one JSON object. Only the answer of `claim` contains a lease token.
Exit codes: 0 for a complete pass or an accepted operation, 1 for visible gaps or a refused
operation, 2 for invalid input, 3 for a busy or unavailable registry.
"""
from __future__ import annotations

import argparse
from collections.abc import Callable, Iterable
from datetime import datetime, timezone
import errno
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
from typing import Any, NamedTuple, NoReturn, TextIO

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import delivery_closure
from delivery_cleanup import ARCHIVE, MANIFEST, MANIFEST_LIMIT
from delivery_locks import GATE_DIRECTORY, Blocked, check_directory, open_private, spec_identity
from retro_closure import verify_candidate
import retro_delivery_report as delivery_report
from retro_events import FILE_LIMIT, Registry
import usage_telemetry_contract as contract

Json = dict[str, Any]
Clock = Callable[[], str]

DOCUMENT_LIMIT = 16 * 1024 * 1024
LINK_LIMIT = 4096
ATTEMPTS = 3  # for a lock that another writer holds for one short change

_POLICY_FIELDS = {"schema_version", "kind", "policy_id", "revision", "enabled", "project_id",
                  "registry", "checkouts", "tasks", "closures", "roster", "hints", "retention",
                  "interval_seconds", "lease_seconds", "deadline_seconds"}
_HINT_FIELDS = {"schema_version", "kind", "mode", "checkout", "spec_path", "task_path",
                "response_digest"}
_ROSTER_FIELDS = {"schema_version", "kind", "assignments", "signals", "watermarks"}
_NAMED = re.compile(r"[0-9a-f]{64}\.json")
_UNAVAILABLE = frozenset({"busy", "registry_damaged", "unsupported_version"})
_ACCEPTED = frozenset({"leased", "saved", "acknowledged", "settled", "unchanged"})
_EXIT_CODES = {"complete": 0, "verified": 0, "incomplete": 1, "inconclusive": 1, "refused": 1,
               "unresolved": 1, "invalid": 2, "unavailable": 3}


class Stop(Exception):
    """End a command with a status and its reason."""

    def __init__(self, status: str, reason: str) -> None:
        super().__init__(reason)
        self.status, self.reason = status, reason


def _known(value: Any) -> Json:
    return {"value": value, "reason": None}


def _unknown(reason: str) -> Json:
    return {"value": None, "reason": reason}


# Files

def _read_all(descriptor: int, limit: int) -> bytes:
    with os.fdopen(descriptor, "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise OSError(errno.EINVAL, "not a regular file")
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise OSError(errno.EFBIG, "the file exceeds the read limit")
    return data


def _read_private(path: str | Path, limit: int = DOCUMENT_LIMIT) -> bytes:
    """Read a bounded file that only its owner can use. Everything unsafe is an OSError."""
    _refuse_store(str(path))
    try:
        return _read_all(open_private(Path(path), os.O_RDONLY, "observer file"), limit)
    except Blocked:
        raise OSError(errno.EPERM, "not a private regular file") from None


def _refuse_store(path: str) -> None:
    if delivery_report._is_in_store(path, delivery_report._shared_stores()):
        raise OSError(errno.EPERM, "the observer reads no log store")


class Evidence:
    """Read retained evidence without following a link, and keep the manifests of a candidate."""

    def __init__(self) -> None:
        self.manifests: dict[str, bytes] = {}

    def read(self, path: str) -> bytes:
        _refuse_store(path)
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
        data = _read_all(os.open(path, flags), MANIFEST_LIMIT)
        if Path(path).name == MANIFEST:
            self.manifests[path] = data
        return data


def _decode(data: bytes) -> Any:
    """Decode strict and bounded JSON of the owner, or raise ValueError."""
    try:
        document = contract.parse_json(data)
        contract._bounded_tree(document)
    except RecursionError:
        raise ValueError("too deeply nested") from None
    return document


def _parse(data: bytes, kind: str, fields: set[str]) -> Json:
    """Decode one versioned record of the owner, or raise ValueError."""
    document = _decode(data)
    contract._fields(document, fields)
    contract._version(document["schema_version"])
    contract._choice(document["kind"], frozenset({kind}))
    return document


def _loads(data: bytes) -> Json:
    """Decode a record of the finalization or the delivery only to find its evidence."""
    try:
        document = json.loads(data)
    except RecursionError:
        raise ValueError("too deeply nested") from None
    if not isinstance(document, dict):
        raise ValueError("not an object")
    return document


# Policy

def _require(condition: bool) -> None:
    if not condition:
        raise ValueError("invalid input")


def _distinct(values: Any, check: Callable[[Any], None]) -> None:
    _require(isinstance(values, list))
    for value in values:
        check(value)
    _require(len(set(values)) == len(values))


def _check_relative(value: Any) -> None:
    delivery_report._require_path(f"/{value}" if isinstance(value, str) else None)


def _check_policy(policy: Json) -> None:
    for field in ("policy_id", "project_id"):
        contract._identifier(policy[field])
    for field in ("revision", "interval_seconds", "lease_seconds", "deadline_seconds"):
        _require(type(policy[field]) is int and policy[field] > 0)
    _require(type(policy["enabled"]) is bool and type(policy["hints"]) is bool)
    for path in (policy["registry"], *([] if policy["roster"] is None else [policy["roster"]])):
        delivery_report._require_path(path)
    _distinct(policy["checkouts"], delivery_report._require_path)
    _require(isinstance(policy["tasks"], list) and isinstance(policy["closures"], list))
    for task in policy["tasks"]:
        contract._fields(task, {"task_id", "aliases", "result_ids"})
        _distinct(task["aliases"], _check_relative)
        _distinct(task["result_ids"], contract._identifier)
    _distinct([task["task_id"] for task in policy["tasks"]], contract._identifier)
    retention = policy["retention"]
    contract._fields(retention, {"confirmed", "reference"})
    _require(type(retention["confirmed"]) is bool)
    _require(retention["reference"] is None and not retention["confirmed"]
             or isinstance(retention["reference"], str) and bool(retention["reference"].strip()))


class Policy:
    """The authorization of the owner, bound to the bytes that were read first."""

    def __init__(self, path: str) -> None:
        self.path = path
        try:
            self.data = _read_private(path)
            self.document = _parse(self.data, "observer_policy", _POLICY_FIELDS)
            _check_policy(self.document)
        except FileNotFoundError:
            raise Stop("refused", "policy_absent") from None
        except OSError:
            raise Stop("refused", "policy_unavailable") from None
        except ValueError:
            raise Stop("invalid", "policy_invalid") from None

    def __getitem__(self, field: str) -> Any:
        return self.document[field]

    def require_grant(self) -> None:
        if not self["enabled"]:
            raise Stop("refused", "policy_disabled")
        if not self["retention"]["confirmed"]:
            raise Stop("refused", "retention_unconfirmed")

    def require_unchanged(self) -> None:
        """Stop before a change that the present policy may no longer permit."""
        try:
            is_same = _read_private(self.path) == self.data
        except OSError:
            is_same = False
        if not is_same:
            raise Stop("inconclusive", "policy_changed")

    def summary(self) -> Json:
        return {name: self[name] for name in ("policy_id", "revision", "enabled", "project_id")}

    # Identities. A path is only looked up here and never becomes an identity itself.

    def task_of(self, task_path: str) -> str:
        """Return the one task with this path as an alias, or raise `Unmapped`."""
        identity = spec_identity(task_path)
        return self._only(task["task_id"] for task in self["tasks"]
                          if identity in map(spec_identity, task["aliases"]))

    def require_checkout(self, path: str) -> None:
        if path not in self["checkouts"]:
            raise Unmapped("checkout_unmapped")

    def excluded_result(self, item: Json) -> str | None:
        """Tell why a roster item is outside the policy, or return None."""
        if item["project_id"] != self["project_id"]:
            return "project_unmapped"
        try:
            task = self._only((task["task_id"] for task in self["tasks"]
                               if item["assignment"]["result_id"] in task["result_ids"]), "result")
        except Unmapped as error:
            return error.reason
        return None if task == item["task_id"] else "identity_mismatch"

    @staticmethod
    def _only(tasks: Iterable[str], subject: str = "task") -> str:
        found = list(tasks)
        if len(found) != 1:
            raise Unmapped(f"{subject}_ambiguous" if found else f"{subject}_unmapped")
        return found[0]


class Unmapped(Exception):
    """The evidence gives no identity that the policy maps, or names none."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


# Candidates

class Entry:
    """One closure of a pass with the places that named it, and what became of it."""

    def __init__(self, source: str, reference: str, candidate: Any = None,
                 reason: str | None = None) -> None:
        self.sources = [{"kind": source, "reference": reference}]
        self.candidate, self.reason = candidate, reason
        self.spec: str | None = None
        self.proof: Json | None = None
        self.event: Json | None = None
        self.delivery: Json | None = None

    def refuse(self, reason: str) -> None:
        self.reason = reason

    def key(self) -> tuple[str, ...] | None:
        """Identify the completion that a proof states."""
        if self.proof is None:
            return None
        finish = self.proof["finish"]
        return self.proof["task_id"], self.proof["mode"], finish["closure_id"], finish["revision"]

    def evidence_path(self) -> str | None:
        """Return the response or the delivery record that the candidate starts from."""
        if not isinstance(self.candidate, dict):
            return None
        return self.candidate.get("response") or self.candidate.get("delivery_record")

    def row(self) -> Json:
        """Describe the closure. The reasons explain every field that is null."""
        candidate = self.candidate if isinstance(self.candidate, dict) else {}
        proof = self.proof or {
            "task_id": candidate.get("task_id"), "mode": candidate.get("mode"),
            "finish": {"closure_id": None, "revision": None},
            "delivery": {"status": None, "reason": self.reason},
            "parent_run": {"status": None, "reason": self.reason}}
        delivery = self.delivery or proof["delivery"]
        status = "unresolved" if self.reason else (
            "provisional" if delivery["status"] == "provisional" else "verified")
        reasons = [self.reason or delivery["reason"]]
        return {"sources": self.sources, "task_id": proof["task_id"], "mode": proof["mode"],
                "status": status, "reasons": [reason for reason in reasons if reason],
                "closure_id": proof["finish"]["closure_id"],
                "finish_revision": proof["finish"]["revision"], "delivery": delivery,
                "parent_run": proof["parent_run"], "cost_status": "provisional",
                "event": self.event}


class Discovery:
    """Find the evidence that saved responses and hints point to, by the mapping of the policy."""

    def __init__(self, policy: Policy) -> None:
        self.policy = policy
        self.directory = Path(policy["registry"])
        self.commons = sorted({common for path in policy["checkouts"]
                               if (common := _common_directory(Path(path))) is not None})

    def files(self, folder: str) -> list[tuple[str, bytes | None]]:
        """Return every file with a name for its digest, or None instead of damaged bytes."""
        directory = self.directory / folder
        try:
            check_directory(directory, "observer folder")
            names = sorted(name for name in os.listdir(directory) if name.endswith(".json"))
        except FileNotFoundError:
            return []
        except Blocked:
            raise OSError(errno.EPERM, "the folder is not private") from None
        return [(name, self._named(directory / name)) for name in names]

    def _under_commons(self, pattern: str) -> list[Path]:
        return [path for common in self.commons for path in sorted(common.glob(pattern))]

    @staticmethod
    def _named(path: Path) -> bytes | None:
        try:
            data = _read_private(path, FILE_LIMIT)
        except OSError:
            return None
        digest = hashlib.sha256(data).hexdigest()
        return data if _NAMED.fullmatch(path.name) and path.stem == digest else None

    def response(self, name: str, data: bytes | None) -> Entry:
        reference = f"responses/{name}"
        if data is None:
            return Entry("response", reference, reason="response_invalid")
        try:
            answer = _loads(data)
        except ValueError:
            return Entry("response", reference, reason="response_invalid")
        return self._entry("response", reference, answer, response=str(self.directory / reference))

    def hint(self, name: str, data: bytes | None, responses: dict[str, Entry]) -> list[Entry]:
        """Return new entries. A hint for a saved response joins the entry of that response."""
        reference = f"hints/{name}"
        try:
            hint = self._check_hint(data)
        except ValueError:
            return [Entry("hint", reference, reason="hint_invalid")]
        try:
            self.policy.require_checkout(hint["checkout"])
            if hint["mode"] == "managed":
                return self._records(reference, hint)
            entry = responses.get(f"{hint['response_digest']}.json")
            if entry is None:
                raise Unmapped("finish_response_missing")
            if entry.candidate is not None and not self._agrees(hint, entry):
                raise Unmapped("identity_mismatch")
        except Unmapped as error:
            return [Entry("hint", reference, reason=error.reason)]
        entry.sources.append({"kind": "hint", "reference": reference})
        return []

    @staticmethod
    def _check_hint(data: bytes | None) -> Json:
        _require(data is not None)
        hint = _parse(data or b"", "finalization_hint", _HINT_FIELDS)
        contract._choice(hint["mode"], frozenset({"standalone", "managed"}))
        delivery_report._require_path(hint["checkout"])
        _check_relative(hint["spec_path"])
        if hint["task_path"] is not None:
            _check_relative(hint["task_path"])
        if hint["response_digest"] is not None:
            contract._hash(hint["response_digest"])
            _require(hint["mode"] == "standalone")
        return hint

    def _agrees(self, hint: Json, entry: Entry) -> bool:
        """Tell whether a hint names the checkout, the specification and the task found."""
        return (entry.candidate["journal"].startswith(f"{hint['checkout']}/")
                and entry.spec == spec_identity(hint["spec_path"])
                and (hint["task_path"] is None
                     or self.policy.task_of(hint["task_path"]) == entry.candidate["task_id"]))

    def _records(self, reference: str, hint: Json) -> list[Entry]:
        """Find the delivery records of the specification in the checkout of a managed hint."""
        found, reason = [], "receipt_missing"
        for path in self._under_commons(f"{GATE_DIRECTORY}/*.json"):
            try:
                record = _loads(Evidence().read(str(path)))
                spec = spec_identity(record["identity"]["spec"])
                if (record["root"], spec) != (hint["checkout"], spec_identity(hint["spec_path"])):
                    continue
                answers = [row["evidence"] for row in record["receipts"]
                           if row["stage"] == "finalization"]
            except (OSError, ValueError, KeyError, TypeError):
                reason = "evidence_unavailable"
                continue
            found += [self._entry("hint", reference, answer, delivery_record=str(path))
                      for answer in answers[:1]]
        for entry in found:
            if entry.candidate is not None and not self._agrees(hint, entry):
                entry.refuse("identity_mismatch")
        return found or [Entry("hint", reference, reason=reason)]

    def _entry(self, source: str, reference: str, answer: Json, **evidence: str) -> Entry:
        try:
            entry = Entry(source, reference, self._candidate(answer, **evidence))
            root = Path(answer["journal_path"]).parents[4]
            spec = Path(answer["resolution"]["spec_path"]).relative_to(root)
            entry.spec = spec_identity(spec.as_posix())
            return entry
        except Unmapped as error:
            return Entry(source, reference, reason=error.reason)
        except (KeyError, IndexError, TypeError, ValueError, AttributeError):
            return Entry(source, reference, reason="record_invalid")

    def _candidate(self, answer: Json, *, response: str | None = None,
                   delivery_record: str | None = None) -> Json:
        """Name the evidence of an answer. Only the verifier decides whether it proves a finish."""
        resolution, journal = answer["resolution"], Path(answer["journal_path"])
        root = journal.parents[4]
        self.policy.require_checkout(str(root))
        original, final, spec = (
            Path(resolution[name]).relative_to(root).as_posix()
            for name in ("original_task_path", "task_path", "spec_path"))
        checkouts = sorted(self.policy["checkouts"], key=lambda path: path != str(root))
        states = [Path(checkout) / final / "state.md" for checkout in checkouts]
        owner = hashlib.sha256(spec_identity(spec).encode()).hexdigest()
        return {"project_id": self.policy["project_id"], "task_id": self.policy.task_of(original),
                "mode": "managed" if response is None else "standalone", "response": response,
                "delivery_record": delivery_record, "journal": str(journal),
                "state": str(next(filter(os.path.lexists, states), states[0])),
                "archives": [str(path.parent)
                             for path in self._under_commons(f"{ARCHIVE}/{owner}/*/{MANIFEST}")],
                "parent_run": None, "corrections": []}


def _common_directory(checkout: Path) -> Path | None:
    """Return the common directory of a checkout, which its files name, or None without one."""
    link = checkout / ".git"
    try:
        if stat.S_ISDIR(link.lstat().st_mode):
            return link
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
        name = _read_all(os.open(link, flags), LINK_LIMIT).decode()
        if not name.startswith("gitdir: "):
            return None
        private = checkout / name.removeprefix("gitdir: ").strip()
        common = _read_all(os.open(private / "commondir", flags), LINK_LIMIT).decode().strip()
        return (private / common).resolve()
    except (OSError, ValueError):
        return None


# The pass

class Pass:
    """One pass over the authorized evidence. When it stops early, it keeps the rows it has."""

    def __init__(self, policy: Policy, clock: Clock) -> None:
        self.policy, self.clock = policy, clock
        self.registry: Registry | None = None
        self.stored: Json | None = None
        self.entries: list[Entry] = []
        self.coverage: Json = dict.fromkeys(("closures", "responses", "hints", "roster"),
                                            _unknown("not_reached"))
        self.recovery: Json = {"events": [], "held": []}
        self.triage = Triage(_unknown("not_reached"))

    def run(self) -> None:
        self.policy.require_grant()
        self.registry = _open_registry(self.policy, self.policy.require_unchanged)
        stored = _snapshot(self.registry)
        if stored["project_id"] not in (None, self.policy["project_id"]):
            raise Stop("invalid", "registry_unmapped")
        self._collect(stored)
        self._register()
        self._recover()
        self._triage(stored)
        self.policy.require_unchanged()

    def look_again(self) -> None:
        """Read what is stored now, also after an early stop.

        An earlier proof can be read again, so a row shows the delivery of the latest version.
        """
        if self.registry is None:
            return
        stored = _snapshot(self.registry)
        latest = {event["event_id"]: event["versions"][-1] for event in stored["events"]}
        for entry in self.entries:
            if entry.event is not None and entry.reason is None:
                version = latest[entry.event["event_id"]]
                entry.delivery = self.registry.proof(version["proof_digest"])["delivery"]
        self.stored = stored

    def describe(self) -> Json:
        facts = {"policy": self.policy.summary(), "coverage": self.coverage,
                 "closures": [entry.row() for entry in self.entries],
                 "recovered": self.recovery["events"], "held": self.recovery["held"],
                 "gaps": self.triage.gaps, "conflicts": self.triage.conflicts}
        if self.stored is not None:
            facts.update(_stored_rows(self.stored), registry=_registry_summary(self.stored))
        return facts

    def open_reasons(self) -> set[str]:
        statuses = [entry.row()["status"] for entry in self.entries]
        return _open_reasons(statuses, self.coverage, self.triage, self.stored,
                             self.recovery["held"])

    # Verification

    def _collect(self, stored: Json) -> None:
        for number, candidate in enumerate(self.policy["closures"]):
            self.entries.append(Entry("policy", f"closures/{number}", candidate))
        self.coverage["closures"] = _known({"found": len(self.entries)})
        discovery = Discovery(self.policy)
        responses = {name: discovery.response(name, data)
                     for name, data in self._files(discovery, "responses")}
        found = list(responses.values())
        if self.policy["hints"]:
            for name, data in self._files(discovery, "hints"):
                found += discovery.hint(name, data, responses)
        else:
            self.coverage["hints"] = _unknown("hints_disabled")
        for entry in self.entries:
            self._verify(entry)
        for entry in found:
            if not self._joins(entry, Entry.evidence_path):
                entry.proof = self._registered_proof(entry, stored)
                if entry.proof is None:
                    self._verify(entry)
                if not self._joins(entry, Entry.key):
                    self.entries.append(entry)

    def _files(self, discovery: Discovery, folder: str) -> list[tuple[str, bytes | None]]:
        """List a folder and report its coverage, also when it could not be listed."""
        try:
            files = discovery.files(folder)
        except OSError:
            self.coverage[folder] = _unknown(f"{folder}_unavailable")
            return []
        self.coverage[folder] = _known({"found": len(files)})
        return files

    def _joins(self, entry: Entry, key: Callable[[Entry], Any]) -> bool:
        """Add the sources of an entry to an earlier one that is the same closure."""
        value = key(entry)
        for known in self.entries if value is not None else ():
            if key(known) == value:
                known.sources += entry.sources
                return True
        return False

    def _verify(self, entry: Entry) -> None:
        """Keep the proof of a candidate whose identities are those of the policy."""
        if entry.reason is not None:
            return
        evidence = Evidence()
        try:
            answer = verify_candidate(entry.candidate, evidence.read)
            if answer["proof"] is None:
                entry.refuse(answer["reasons"][0])
                return
            self._check_identity(answer["proof"], evidence)
            entry.proof = answer["proof"]
        except ValueError:
            entry.refuse("candidate_invalid")
        except Unmapped as error:
            entry.refuse(error.reason)

    def _check_identity(self, proof: Json, evidence: Evidence) -> None:
        """Compare the statements of the candidate with the places that the evidence names."""
        if proof["project_id"] != self.policy["project_id"]:
            raise Unmapped("project_unmapped")
        if self.policy.task_of(proof["task_path"]) != proof["task_id"]:
            raise Unmapped("identity_mismatch")
        places = {item["role"]: item["path"] for item in proof["evidence"]}
        manifest = places.get("archive_manifest")
        self.policy.require_checkout(
            str(Path(places["journal"]).parents[4]) if manifest is None
            else _loads(evidence.manifests[manifest])["worktree"])
        self.policy.require_checkout(
            places["state"].removesuffix(f"/{proof['task_path']}/state.md"))

    def _registered_proof(self, entry: Entry, stored: Json) -> Json | None:
        """Return the stored proof of a finish that a saved response repeats.

        Its evidence can be gone by now, and an answer that a later finish call repeated has other
        bytes for the same revision. Neither is a second completion.
        """
        if entry.candidate is None or entry.candidate["response"] is None:
            return None
        try:
            revision = _loads(_read_private(entry.candidate["response"]))["revision"]
        except (OSError, ValueError, KeyError):
            return None
        for event in stored["events"]:
            for version in event["versions"]:
                if (event["task_id"], version["finish_revision"], version["mode"]) == (
                        entry.candidate["task_id"], revision, "standalone"):
                    return self.registry.proof(version["proof_digest"])
        return None

    # Changes

    def _attempt(self, change: Callable[[str], Json]) -> Json:
        """Run one change with a fresh time for each attempt, or stop without the registry."""
        for _ in range(ATTEMPTS):
            answer = change(self.clock())
            if answer["status"] != "busy":
                break
        return _available(answer)

    def _register(self) -> None:
        """Register in the order of creation, so that a reopening precedes its next closure."""
        proven = [entry for entry in self.entries if entry.proof is not None]
        proven.sort(key=lambda entry: _instant(entry.proof["finish"]["created_at"]))
        for entry in proven:
            answer = self._attempt(lambda now: self.registry.register(entry.proof, now))
            if answer["status"] not in ("created", "superseded", "unchanged"):
                entry.refuse(answer.get("reason", answer["status"]))
            if answer["event_id"] is not None:
                entry.event = {name: answer[name]
                               for name in ("status", "event_id", "generation", "version")}

    def _recover(self) -> None:
        answer = self._attempt(self.registry.recover)
        self.recovery = {name: answer.get(name, []) for name in ("events", "held")}

    def _triage(self, stored: Json) -> None:
        self.triage = _triage(self.policy, stored, lambda *inputs: self._attempt(
            lambda now: self.registry.sweep(*inputs, now, self.policy["deadline_seconds"])))
        self.coverage["roster"] = self.triage.coverage


def _instant(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


# The roster

class Roster(NamedTuple):
    project_id: str
    assignments: list[Json]
    signals: list[Any]
    watermarks: list[Any]
    coverage: Json

    def open_results(self) -> frozenset[str]:
        return frozenset(item["assignment"]["result_id"]
                         for item in self.assignments if not item["closed"])

    def inputs(self) -> tuple[Any, ...]:
        return self.project_id, self.assignments, self.signals, self.watermarks


def _load_roster(policy: Policy, stored: Json) -> Roster:
    """Return the assignments of the policy, and name the ones that it does not map or that miss.

    A result with stored triage or cursors stays expected, because it gets no link without its item.
    """
    if policy["roster"] is None:
        raise Unmapped("roster_not_configured")
    try:
        document = _parse(_read_private(policy["roster"]), "assignment_roster", _ROSTER_FIELDS)
        kept, excluded, foreign = [], [], set()
        for item in document["assignments"]:
            reason = policy.excluded_result(item)
            if reason is None:
                kept.append(item)
            else:
                excluded.append({"project_id": item["project_id"], "reason": reason,
                                 "result_id": item["assignment"]["result_id"]})
                foreign |= {attempt["attempt_id"] for attempt in item["attempts"]}
        foreign -= {attempt["attempt_id"] for item in kept for attempt in item["attempts"]}
        signals, watermarks = ([row for row in document[name] if row["attempt_id"] not in foreign]
                               for name in ("signals", "watermarks"))
        listed = {item["assignment"]["result_id"] for item in kept}
    except OSError:
        raise Unmapped("roster_unavailable") from None
    except (ValueError, KeyError, TypeError):
        raise Unmapped("roster_invalid") from None
    expected = {result for task in policy["tasks"] for result in task["result_ids"]}
    expected |= {row["result_id"] for row in stored["cursors"]}
    expected |= {row["key"]["result_id"] for row in stored["triage"]}
    missing = sorted(expected - listed)
    return Roster(policy["project_id"], kept, signals, watermarks, _known(
        {"assignments": len(kept), "excluded": excluded, "missing": missing}))


class Triage(NamedTuple):
    """What a sweep of the roster found, or the reason why there was none."""

    coverage: Json
    gaps: Iterable[Json] = ()
    conflicts: Iterable[Json] = ()
    open_results: frozenset[str] = frozenset()


def _triage(policy: Policy, stored: Json, sweep: Callable[..., Json]) -> Triage:
    try:
        roster = _load_roster(policy, stored)
        found = _available(sweep(*roster.inputs()))
    except Unmapped as error:
        return Triage(_unknown(error.reason))
    except ValueError:
        return Triage(_unknown("roster_invalid"))
    return Triage(roster.coverage, found["gaps"], found["conflicts"], roster.open_results())


# Results

def _open_registry(policy: Policy, guard: Callable[[], None] = lambda: None,
                   **options: Any) -> Registry:
    return Registry(policy["registry"], guard=guard, **options)


def _available(answer: Json) -> Json:
    """Return an answer of the registry, or stop when it could not be used."""
    if answer["status"] in _UNAVAILABLE:
        raise Stop("unavailable", answer["status"])
    return answer


def _snapshot(registry: Registry) -> Json:
    return _available(registry.snapshot())["registry"]


def _stored_rows(stored: Json) -> Json:
    return {name: stored[name] for name in ("triage", "links", "reconciliation")}


def _registry_summary(stored: Json) -> Json:
    return {name: stored[name] for name in ("revision", "clock", "last_time")}


def _visible_registry(stored: Json) -> Json:
    """Return the state of the registry without a lease token."""
    events = [{**event, "versions": [
        {**version, "lease": version["lease"] and {
            name: version["lease"][name] for name in ("claimed_at", "expires_at")}}
        for version in event["versions"]]} for event in stored["events"]]
    return {**_registry_summary(stored), "events": events}


def _open_reasons(statuses: list[str], coverage: Json, triage: Triage, stored: Json,
                  held: list[str]) -> set[str]:
    """Name every kind of gap that is visible.

    An interruption is open until its assignment is closed in the roster or linked to a finish.
    """
    unfinished = triage.open_results - {link["result_id"] for link in stored["links"]}
    roster = coverage["roster"]["value"] or {"excluded": [], "missing": []}
    reasons = {
        "closures_unresolved": "unresolved" in statuses,
        "closures_provisional": "provisional" in statuses,
        "interruptions_open": any(
            row["state"] == delivery_closure.INTERRUPTED and row["key"]["result_id"] in unfinished
            for row in stored["triage"]),
        "signal_gaps": bool(triage.gaps), "signal_conflicts": bool(triage.conflicts),
        "roster_incomplete": bool(roster["excluded"] or roster["missing"]),
        "reconciliation_required": bool(stored["reconciliation"]),
        "effects_outstanding": bool(held), "clock_uncertain": stored["clock"] == "uncertain"}
    not_read = {entry["reason"] for entry in coverage.values()
                if entry["reason"] not in (None, "hints_disabled", "roster_not_configured")}
    return {reason for reason, is_open in reasons.items() if is_open} | not_read


def _duration(started: str, finished: str) -> Json:
    seconds = (_instant(finished) - _instant(started)).total_seconds()
    return _known(seconds) if seconds >= 0 else _unknown("clock_uncertain")


def _stopped(action: Callable[[], None]) -> Stop | None:
    """Run a part of a pass and return why it stopped early."""
    try:
        action()
    except Stop as stop:
        return stop
    except (Blocked, OSError):
        return Stop("unavailable", "registry_unavailable")
    return None


def reconcile(path: str, clock: Clock) -> Json:
    """Run one pass and describe everything that it verified, stored or could not prove."""
    started = clock()
    result: Json = {
        "schema_version": 1, "kind": "observer_pass", "policy": None, "registry": None,
        "coverage": None, "closures": [], "recovered": [], "held": [], "triage": [], "links": [],
        "gaps": [], "conflicts": [], "reconciliation": [], "started_at": started}
    try:
        observer = Pass(Policy(path), clock)
    except Stop as refusal:
        stop: Stop | None = refusal
    else:
        stop = _stopped(observer.run)
        unread = _stopped(observer.look_again)
        stop = stop or unread
        result.update(observer.describe())
    reasons = {stop.reason} if stop else observer.open_reasons()
    status = stop.status if stop else "incomplete" if reasons else "complete"
    finished = clock()
    return {**result, "status": status, "reasons": sorted(reasons), "finished_at": finished,
            "duration_seconds": _duration(started, finished)}


def show(path: str, clock: Clock) -> Json:
    """Describe the registry and the present gaps without a change, also under a disabled policy."""
    policy = Policy(path)
    registry = _open_registry(policy)
    stored = _snapshot(registry)
    triage = _triage(policy, stored, lambda *inputs: registry.preview(
        *inputs, clock(), policy["deadline_seconds"]))
    coverage = {"roster": triage.coverage}
    held = [event["event_id"] for event in stored["events"]
            if any(effect["settled_at"] is None for effect in event["effects"])]
    statuses = [event["versions"][-1]["delivery_status"] for event in stored["events"]]
    reasons = _open_reasons(statuses, coverage, triage, stored, held)
    return {"schema_version": 1, "kind": "observer_status", "policy": policy.summary(),
            "status": "incomplete" if reasons else "complete", "reasons": sorted(reasons),
            "registry": _visible_registry(stored), "held": held, "coverage": coverage,
            "gaps": triage.gaps, "conflicts": triage.conflicts, **_stored_rows(stored)}


# Command line

class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        raise Stop("invalid", "arguments_invalid")


_OPTIONS: dict[str, tuple[str, ...]] = {
    "reconcile": ("policy",), "status": ("policy",), "check": ("candidate",),
    "claim": ("policy", "event", "version"),
    "save-result": ("policy", "event", "version", "token", "result"),
    "acknowledge": ("policy", "event", "version", "token", "result-digest"),
    "start-effect": ("policy", "event", "version", "token", "effect"),
    "settle-effect": ("policy", "event", "effect", "evidence-digest"),
    "confirm-clock": ("policy", "revision")}
_NEW_WORK = ("claim", "start-effect")


def _parse_arguments(arguments: list[str]) -> argparse.Namespace:
    parser = _Parser(description="Reconcile verified finalizations into a private registry.",
                     allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, options in _OPTIONS.items():
        command = commands.add_parser(name, allow_abbrev=False)
        for option in options:
            command.add_argument(f"--{option}", required=True,
                                 type=int if option in ("version", "revision") else str)
    return parser.parse_args(arguments)


def _check(options: argparse.Namespace) -> Json:
    """Verify one candidate for a manual review. It needs no policy and stores nothing."""
    try:
        answer = verify_candidate(_decode(_read_private(options.candidate)), Evidence().read)
    except OSError:
        raise Stop("invalid", "candidate_unavailable") from None
    except ValueError:
        raise Stop("invalid", "candidate_invalid") from None
    return {"schema_version": 1, "kind": "candidate_check", **answer}


def _operate(options: argparse.Namespace, clock: Clock,
             token_source: Callable[[], str] | None) -> Json:
    policy = Policy(options.policy)
    if options.command in _NEW_WORK:
        policy.require_grant()
    data = b""
    if options.command == "save-result":
        try:
            data = _read_private(options.result, FILE_LIMIT)
        except OSError:
            raise Stop("invalid", "result_unavailable") from None
    registry = _open_registry(policy, policy.require_unchanged,
                              **({} if token_source is None else {"token_source": token_source}))
    event = getattr(options, "event", None)
    now = clock()
    actions: dict[str, Callable[[], Json]] = {
        "claim": lambda: registry.claim(event, options.version, now, policy["lease_seconds"]),
        "save-result": lambda: registry.save_result(event, options.version, options.token, data,
                                                    now),
        "acknowledge": lambda: registry.acknowledge(event, options.version, options.token,
                                                    options.result_digest, now),
        "start-effect": lambda: registry.start_effect(event, options.version, options.token,
                                                      options.effect, now),
        "settle-effect": lambda: registry.settle_effect(event, options.effect,
                                                        options.evidence_digest, now),
        "confirm-clock": lambda: registry.confirm_clock(now, options.revision)}
    return actions[options.command]()


def _exit_code(command: str, answer: Json) -> int:
    status = answer["status"]
    if command == "start-effect":  # Only a new record permits the effect.
        return 0 if status == "saved" else 3 if status in _UNAVAILABLE else 1
    if status in _EXIT_CODES:
        return _EXIT_CODES[status]
    return 0 if status in _ACCEPTED else 3 if status in _UNAVAILABLE else 1


def _now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def main(arguments: list[str], output: TextIO, *, clock: Clock = _now,
         token_source: Callable[[], str] | None = None) -> int:
    """Run one command, print its answer and return the exit code."""
    command = ""
    try:
        options = _parse_arguments(arguments)
        command = options.command
        if command == "reconcile":
            answer = reconcile(options.policy, clock)
        elif command == "status":
            answer = show(options.policy, clock)
        else:
            answer = (_check(options) if command == "check"
                      else _operate(options, clock, token_source))
    except Stop as stop:
        answer = {"status": stop.status, "reasons": [stop.reason]}
    except ValueError:
        answer = {"status": "invalid", "reasons": ["arguments_invalid"]}
    except (Blocked, OSError):
        answer = {"status": "unavailable", "reasons": ["registry_unavailable"]}
    output.write(json.dumps(answer, sort_keys=True) + "\n")
    output.flush()
    return _exit_code(command, answer)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], sys.stdout))
