#!/usr/bin/env python3
"""Run one explicit pass that turns retained finish evidence into registered events.

A pass starts only with a private policy file in which the owner enabled the observer and
confirmed the retention of the evidence. It verifies the closures of the policy, the saved
responses and the hints, registers every verified proof, recovers expired leases and stores the
triage of the assignment roster. It starts, repeats and completes no finalization. Evidence that
proves nothing stays in the result with its reason, so a gap is visible in every pass.

A pass also reads the finalization journal of each task of the policy at its fixed places in the
listed checkouts. A complete one whose finish no source and no registered proof covers is a gap. It
is never a proof. The name of a journal is a digest of the physical path of its checkout. So an existing
checkout that is listed in another spelling is a gap of its own, and nothing is read through it.

Each source of evidence is judged on its own, and only accepted ones are joined. What the
registry refuses about one candidate is the answer for that candidate, and the pass goes on.
The policy is read again before the first write of each change, also of a proof or a result, and
before the registry is replaced. If its bytes changed, the pass ends as `inconclusive`, and what
it stored before stays. An interrupted pass is repeated as a whole. Each change takes a fresh
time directly before it.

A pass and `status` use one rule for what is still open in the registry and the roster. Only a pass
reads the evidence, so `status` names no unresolved source and no finish without a proof. The
registry does not store that an assignment was closed, so a finished project keeps its entries in
the roster.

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
import unicodedata

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import delivery_closure
from delivery_cleanup import ARCHIVE, MANIFEST, MANIFEST_LIMIT
from delivery_locks import GATE_DIRECTORY, Blocked, check_directory, open_private, spec_identity
from finalization_archive import identity as journal_id, journal_path
import retro_closure
from retro_closure import Reason, Unresolved, verify_candidate
import retro_delivery_report as delivery_report
from retro_events import FILE_LIMIT, Registry
import usage_telemetry_contract as contract

Json = dict[str, Any]
Clock = Callable[[], str]

DOCUMENT_LIMIT = 16 * 1024 * 1024
LINK_LIMIT = 4096
JOURNALS = Path(".ai/context/finalization")
# A lease or a deadline of at most a hundred years. A longer one can lead to a time that no
# `datetime` holds, and the refusal would then blame the arguments of a command.
DURATION_LIMIT = 100 * 366 * 24 * 60 * 60
NOT_PHYSICAL = "checkout_not_physical"
ATTEMPTS = 3  # for a lock that another writer holds for one short change

_POLICY_FIELDS = {"schema_version", "kind", "policy_id", "revision", "enabled", "project_id",
                  "registry", "checkouts", "tasks", "closures", "roster", "hints", "retention",
                  "interval_seconds", "lease_seconds", "deadline_seconds"}
_HINT_FIELDS = {"schema_version", "kind", "mode", "checkout", "spec_path", "task_path",
                "response_digest"}
_ROSTER_FIELDS = {"schema_version", "kind", "assignments", "signals", "watermarks"}
_NAMED = re.compile(r"[0-9a-f]{64}\.json")
_STAGED = re.compile(r"\.report-[0-9a-f]{32}\.tmp")  # An interrupted save leaves it empty.
_UNAVAILABLE = frozenset({"busy", "registry_damaged", "unsupported_version"})
_LOST = frozenset({Reason.JOURNAL_MISSING, Reason.JOURNAL_CHANGED, Reason.STATE_MISSING,
                   Reason.STATE_CHANGED, Reason.MARKER_INCOMPLETE, Reason.EVIDENCE_UNAVAILABLE})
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


# Checkouts

def _folded(name: str) -> str:
    """Return what all spellings of a name share that differ in letter case or Unicode form."""
    return unicodedata.normalize("NFD", unicodedata.normalize("NFD", name).casefold())


def _is_other_spelling(path: Path) -> bool:
    """Tell whether the parent lists this name only in another spelling.

    A parent that cannot be listed shows no difference, and neither does one that lists no such name.
    """
    try:
        names = os.listdir(path.parent)
    except OSError:
        return False
    return path.name not in names and _folded(path.name) in map(_folded, names)


def _is_misnamed(checkout: str | Path) -> bool:
    """Tell whether an existing checkout has another physical path. This raises no error.

    A path that does not exist or cannot be reached has none, and its own reader says why.
    """
    path = Path(checkout)
    if not os.path.exists(path):
        return False
    try:
        physical = os.path.realpath(path, strict=True)
    except OSError:  # The path can be reached, so only a link in it can fail to be read.
        return True
    return physical != str(path) or any(map(_is_other_spelling, (path, *path.parents[:-1])))


def _named_checkouts(candidate: Json) -> set[Path]:
    """Return the checkouts that the paths of a candidate name."""
    found = {Path(candidate[field].rpartition("/.ai/")[0] or "/") for field in ("journal", "state")
             if candidate[field] is not None}
    return found - {Path("/")}


def _verify(candidate: Any, evidence: Evidence) -> Json:
    """Verify a candidate, and refuse one that names a checkout by another path than its physical one.

    Only a malformed candidate raises an error. Evidence that cannot be read is the answer for this candidate.
    """
    try:
        answer = verify_candidate(candidate, evidence.read)
        reason = NOT_PHYSICAL if any(map(_is_misnamed, _named_checkouts(candidate))) else None
    except OSError:
        reason = Reason.EVIDENCE_UNAVAILABLE
    return answer if reason is None else {"status": "unresolved", "reasons": [reason], "proof": None}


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
    _require(max(policy["lease_seconds"], policy["deadline_seconds"]) <= DURATION_LIMIT)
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
        self.revision: Any = None  # the digest of the journal, if the source names one
        self.proof: Json | None = None
        self.event: Json | None = None
        self.delivery: Json | None = None

    def refuse(self, reason: str) -> None:
        self.reason = reason

    def cause(self) -> str | None:
        """Tell why the closure is unresolved. Without a proof there is always a cause."""
        return self.reason or (None if self.proof else "not_reached")

    def row(self) -> Json:
        """Describe the closure. The reasons explain every field that is null."""
        candidate, cause = self.candidate if isinstance(self.candidate, dict) else {}, self.cause()
        proof = self.proof or {
            "task_id": candidate.get("task_id"), "mode": candidate.get("mode"),
            "finish": {"closure_id": None, "revision": None},
            "delivery": {"status": None, "reason": cause},
            "parent_run": {"status": None, "reason": cause}}
        delivery = self.delivery or proof["delivery"]
        status = "unresolved" if cause else (
            "provisional" if delivery["status"] == "provisional" else "verified")
        reasons = [cause or delivery["reason"]]
        return {"sources": self.sources, "task_id": proof["task_id"], "mode": proof["mode"],
                "status": status, "reasons": [reason for reason in reasons if reason],
                "closure_id": proof["finish"]["closure_id"],
                "finish_revision": proof["finish"]["revision"], "delivery": delivery,
                "parent_run": proof["parent_run"], "cost_status": "provisional",
                "event": self.event}


class Finish(NamedTuple):
    """A journal of a listed task that is complete or cannot be used, as a gap until it is covered."""

    entry: Entry
    closure_id: str | None = None


class Discovery:
    """Find the evidence that saved responses and hints point to, by the mapping of the policy."""

    def __init__(self, policy: Policy) -> None:
        self.policy = policy
        self.directory = Path(policy["registry"])
        self.misnamed = [path for path in policy["checkouts"] if _is_misnamed(path)]
        self.checkouts = [path for path in policy["checkouts"] if path not in self.misnamed]
        self.commons = sorted({common for path in self.checkouts
                               if (common := _common_directory(Path(path))) is not None})

    def finishes(self) -> list[Finish]:
        """Read the journal of every listed task at its fixed places, without a search.

        The name and the content of a journal contain the checkout of its finish. A copy in another
        checkout has the same name, so one closure is one finish with all its places.
        """
        found = {path: Finish(Entry("journal", path, reason=NOT_PHYSICAL)) for path in self.misnamed}
        checkouts, readable = [Path(path) for path in self.checkouts], []
        for checkout in checkouts:
            try:
                os.lstat(f"{checkout / JOURNALS}/.")
                readable.append(checkout)
            except FileNotFoundError:
                continue
            except OSError:  # One row, and not one for each task and place.
                found[str(checkout)] = Finish(
                    Entry("journal", str(checkout), reason=Reason.EVIDENCE_UNAVAILABLE))
        tasks = sorted({spec_identity(alias) for task in self.policy["tasks"]
                        for alias in task["aliases"]})
        for task, root in ((task, root) for task in tasks for root in checkouts):
            recorded = journal_path(root, journal_id(root, root / task))
            for checkout in readable:
                finish = self._finish(task, recorded, checkout / recorded.relative_to(root))
                if finish is None:
                    continue
                key = finish.closure_id or finish.entry.sources[0]["reference"]
                known = found.setdefault(key, finish)
                if known is not finish:
                    known.entry.sources += finish.entry.sources
        return list(found.values())

    def _finish(self, task: str, recorded: Path, place: Path) -> Finish | None:
        """Judge one journal. An absent or incomplete one is no finish."""
        entry = Entry("journal", str(place), reason=Reason.FINISH_RESPONSE_MISSING)
        closure_id = None
        try:
            os.lstat(place)  # Most places are empty, and this is cheaper than the checks of a read.
            source = retro_closure.Evidence("journal", str(place), Evidence().read(str(place)))
            entry.revision = source.digest
            journal = retro_closure._validated_journal(source, recorded)
            closure_id = retro_closure._closure_id(journal)
        except FileNotFoundError:
            return None
        except OSError:
            entry.refuse(Reason.EVIDENCE_UNAVAILABLE)
        except Unresolved as error:
            if error.reason is Reason.JOURNAL_INCOMPLETE:
                return None
            entry.refuse(error.reason)
        try:
            entry.candidate = {"task_id": self.policy.task_of(task)}
        except Unmapped as error:
            entry.refuse(error.reason)
        return Finish(entry, closure_id)

    def files(self, folder: str) -> list[tuple[str, bytes | None]]:
        """Return every entry with its bytes, or None when they do not have its name as digest."""
        directory = self.directory / folder
        try:
            check_directory(directory, "observer folder")
            names = sorted(name for name in os.listdir(directory)
                           if not self._is_staging_rest(directory / name))
        except FileNotFoundError:
            return []
        except Blocked:
            raise OSError(errno.EPERM, "the folder is not private") from None
        return [(name, self._named(directory / name)) for name in names]

    @staticmethod
    def _is_staging_rest(path: Path) -> bool:
        if not _STAGED.fullmatch(path.name):
            return False
        try:
            info = path.lstat()
        except FileNotFoundError:  # A save that is still running removed it.
            return True
        return stat.S_ISREG(info.st_mode) and info.st_size == 0

    def _under_commons(self, pattern: str) -> list[Path]:
        return [path for common in self.commons for path in sorted(common.glob(pattern))]

    @staticmethod
    def _named(path: Path) -> bytes | None:
        if not _NAMED.fullmatch(path.name):
            return None
        try:
            data = _read_private(path, FILE_LIMIT)
        except OSError:
            return None
        digest = hashlib.sha256(data).hexdigest()
        return data if path.stem == digest else None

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
        """Judge a hint on its own, also when its evidence is a saved response."""
        reference = f"hints/{name}"
        try:
            hint = self._check_hint(data)
        except ValueError:
            return [Entry("hint", reference, reason="hint_invalid")]
        try:
            self.policy.require_checkout(hint["checkout"])
            if hint["mode"] == "managed":
                found = self._records(reference, hint)
            else:
                found = [self._answer_of(reference, hint, responses)]
            for entry in found:
                if entry.candidate is not None and not self._agrees(hint, entry):
                    entry.refuse("identity_mismatch")
            return found
        except Unmapped as error:
            return [Entry("hint", reference, reason=error.reason)]

    @staticmethod
    def _answer_of(reference: str, hint: Json, responses: dict[str, Entry]) -> Entry:
        response = responses.get(f"{hint['response_digest']}.json")
        if response is None:
            raise Unmapped("finish_response_missing")
        entry = Entry("hint", reference, response.candidate, response.reason)
        entry.spec = response.spec
        return entry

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
        return found or [Entry("hint", reference, reason=reason)]

    def _entry(self, source: str, reference: str, answer: Json, **evidence: str) -> Entry:
        try:
            entry = Entry(source, reference, self._candidate(answer, **evidence))
            root = Path(answer["journal_path"]).parents[4]
            spec = Path(answer["resolution"]["spec_path"]).relative_to(root)
            entry.spec, entry.revision = spec_identity(spec.as_posix()), answer.get("revision")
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
        checkouts = [str(root), *(path for path in self.checkouts if path != str(root))]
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
        self.recovered: list[Json] = []
        self.triage = Triage(_unknown("not_reached"))

    def run(self) -> None:
        self.policy.require_grant()
        self.registry = _open_registry(self.policy, self.policy.require_unchanged)
        stored = _snapshot(self.registry)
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
                 "recovered": self.recovered,
                 "gaps": self.triage.gaps, "conflicts": self.triage.conflicts}
        if self.stored is not None:
            facts.update(_stored_rows(self.stored), held=_held(self.stored),
                         registry=_registry_summary(self.stored))
        return facts

    def open_reasons(self) -> set[str]:
        reasons = _open_reasons(self.stored, self.coverage, self.triage)
        if any(entry.cause() is not None for entry in self.entries):
            reasons.add("closures_unresolved")
        return reasons

    # Verification

    def _collect(self, stored: Json) -> None:
        for number, candidate in enumerate(self.policy["closures"]):
            self.entries.append(Entry("policy", f"closures/{number}", candidate))
        self.coverage["closures"] = _known({"found": len(self.entries)})
        discovery = Discovery(self.policy)
        # A finish that ends after this look saves its response later, so it is no gap of this pass.
        finishes = discovery.finishes()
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
            self._verify(entry)
            if entry.reason in _LOST:
                self._use_registered_proof(entry, stored)
        self.entries += found
        self.entries += self._uncovered(finishes, stored)

    def _uncovered(self, finishes: list[Finish], stored: Json) -> list[Entry]:
        """Return the finishes without a proof, now or stored, and without a row of their own.

        Only the digest of its journal names one finish. A path or a specification can also belong
        to an earlier finish or to another task, so such a source stands beside the gap.
        """
        proven = {version["closure_id"] for event in stored["events"]
                  for version in event["versions"]}
        proven |= {entry.proof["finish"]["closure_id"] for entry in self.entries if entry.proof}
        named = [entry.revision for entry in self.entries if entry.revision is not None]
        return [finish.entry for finish in finishes
                if finish.closure_id not in proven and finish.entry.revision not in named]

    def _files(self, discovery: Discovery, folder: str) -> list[tuple[str, bytes | None]]:
        """List a folder and report its coverage, also when it could not be listed."""
        try:
            files = discovery.files(folder)
        except OSError:
            self.coverage[folder] = _unknown(f"{folder}_unavailable")
            return []
        self.coverage[folder] = _known({"found": len(files)})
        return files

    def _verify(self, entry: Entry) -> None:
        """Keep the proof of a candidate whose identities are those of the policy."""
        if entry.reason is not None:
            return
        evidence = Evidence()
        try:
            answer = _verify(entry.candidate, evidence)
            if answer["proof"] is None:
                entry.refuse(answer["reasons"][0])
                return
            entry.revision = answer["proof"]["finish"]["revision"]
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

    def _use_registered_proof(self, entry: Entry, stored: Json) -> None:
        """Keep the finish of a saved response whose evidence was lost or changed later.

        The registry holds the proof of the same revision, so this is no second completion.
        """
        if entry.candidate is None or entry.candidate["response"] is None:
            return
        try:
            revision = _loads(_read_private(entry.candidate["response"]))["revision"]
        except (OSError, ValueError, KeyError):
            return
        for event in stored["events"]:
            for version in event["versions"]:
                if (event["task_id"], version["finish_revision"], version["mode"]) == (
                        entry.candidate["task_id"], revision, "standalone"):
                    entry.proof, entry.reason = self.registry.proof(version["proof_digest"]), None
                    return

    # Changes

    def _attempt(self, change: Callable[[str], Json]) -> Json:
        """Run one change with a fresh time for each attempt, or stop without the registry."""
        for _ in range(ATTEMPTS):
            answer = change(self.clock())
            if answer["status"] != "busy":
                break
        return _available(answer)

    def _register(self) -> None:
        """Register every proof, and let the registry decide which ones agree.

        Only `unchanged` says that the version of a row already holds everything that a found
        source proves. A policy entry always keeps its own row, which names that version.
        """
        proven = [entry for entry in self.entries if entry.proof is not None]
        proven.sort(key=_registration_order)
        rows: dict[tuple[str, int], Entry] = {}
        for entry in proven:
            self._register_entry(entry)
            if entry.reason is not None:
                continue
            known = rows.setdefault((entry.event["event_id"], entry.event["version"]), entry)
            if (known is not entry and entry.event["status"] == "unchanged"
                    and entry.sources[0]["kind"] != "policy"):
                known.sources += entry.sources
                self.entries.remove(entry)

    def _register_entry(self, entry: Entry) -> None:
        try:
            answer = self._attempt(lambda now: self.registry.register(entry.proof, now))
        except ValueError:  # The verifier accepts longer values than the registry.
            entry.refuse("proof_beyond_limits")
            return
        except OSError as error:
            if error.errno != errno.EFBIG:
                raise
            entry.refuse("registry_full")
            return
        if answer["status"] not in ("created", "superseded", "unchanged"):
            entry.refuse(answer.get("reason", answer["status"]))
        if answer["event_id"] is not None:
            entry.event = {name: answer[name]
                           for name in ("status", "event_id", "generation", "version")}

    def _recover(self) -> None:
        self.recovered = self._attempt(self.registry.recover).get("events", [])

    def _triage(self, stored: Json) -> None:
        self.triage = _triage(self.policy, stored, lambda *inputs: self._attempt(
            lambda now: self.registry.sweep(*inputs, now, self.policy["deadline_seconds"])))
        self.coverage["roster"] = self.triage.coverage


def _registration_order(entry: Entry) -> tuple[Any, ...]:
    """Order by creation, so that a reopening precedes its next closure, and then by content.

    With more facts first, an older copy in the same pass adds no version of its own. The content
    decides between contradicting proofs, so that the kind and the name of a source never do.
    """
    finish, facts = entry.proof["finish"], entry.proof["facts"]
    # Two proofs with equal facts reach the revision if the journal of a registered response was
    # rewritten later. The first proof is already stored, so the result does not change.
    return (_instant(finish["created_at"]), -len(facts), contract.content_id(facts),
            finish["revision"])


def _instant(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


# The roster

class Roster(NamedTuple):
    project_id: str
    assignments: list[Json]
    signals: list[Any]
    watermarks: list[Any]
    coverage: Json

    def closed_results(self) -> frozenset[str]:
        return frozenset(item["assignment"]["result_id"]
                         for item in self.assignments if item["closed"])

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
    closed_results: frozenset[str] = frozenset()


def _triage(policy: Policy, stored: Json, sweep: Callable[..., Json]) -> Triage:
    try:
        roster = _load_roster(policy, stored)
        found = _available(sweep(*roster.inputs()))
    except Unmapped as error:
        return Triage(_unknown(error.reason))
    except ValueError:
        return Triage(_unknown("roster_invalid"))
    return Triage(roster.coverage, found["gaps"], found["conflicts"], roster.closed_results())


# Results

def _open_registry(policy: Policy, guard: Callable[[], None] = lambda: None,
                   **options: Any) -> Registry:
    return Registry(policy["registry"], project_id=policy["project_id"], guard=guard, **options)


def _require_mapped(answer: Json) -> None:
    if answer["status"] == "registry_unmapped":
        raise Stop("invalid", "registry_unmapped")


def _available(answer: Json) -> Json:
    """Return an answer of the registry, or stop when it could not be used."""
    _require_mapped(answer)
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


def _held(stored: Json) -> list[str]:
    """Return the events with an effect whose outcome is unknown, also of a replaced version."""
    return [event["event_id"] for event in stored["events"]
            if any(effect["settled_at"] is None for effect in event["effects"])]


def _stored_reasons(stored: Json, triage: Triage) -> set[str]:
    """Name every kind of open item in the registry.

    What the policy lists cannot close an item. An interruption ends when the roster marks its
    assignment as closed or a finish is linked. Without a roster its results are not listed.
    """
    ended = triage.closed_results | {link["result_id"] for link in stored["links"]}
    reasons = {
        "closures_provisional": any(event["versions"][-1]["delivery_status"] == "provisional"
                                    for event in stored["events"]),
        "effects_outstanding": bool(_held(stored)),
        "interruptions_open": any(
            row["state"] == delivery_closure.INTERRUPTED and row["key"]["result_id"] not in ended
            for row in stored["triage"]),
        "roster_incomplete": triage.coverage["reason"] == "roster_not_configured"
                             and bool(stored["triage"] or stored["cursors"]),
        "reconciliation_required": bool(stored["reconciliation"]),
        "clock_uncertain": stored["clock"] == "uncertain"}
    return {reason for reason, is_open in reasons.items() if is_open}


def _open_reasons(stored: Json, coverage: Json, triage: Triage) -> set[str]:
    """Add what this run saw to the open items of the registry."""
    roster = triage.coverage["value"] or {"excluded": [], "missing": []}
    reasons = {"signal_gaps": bool(triage.gaps), "signal_conflicts": bool(triage.conflicts),
               "roster_incomplete": bool(roster["excluded"] or roster["missing"])}
    not_read = {entry["reason"] for entry in coverage.values()
                if entry["reason"] not in (None, "hints_disabled", "roster_not_configured")}
    return (_stored_reasons(stored, triage) | not_read
            | {reason for reason, is_open in reasons.items() if is_open})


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
    """Describe the registry and the gaps of the roster without a change or a look at the evidence.

    This works also under a disabled policy.
    """
    policy = Policy(path)
    registry = _open_registry(policy)
    stored = _snapshot(registry)
    triage = _triage(policy, stored, lambda *inputs: registry.preview(
        *inputs, clock(), policy["deadline_seconds"]))
    coverage = {"roster": triage.coverage}
    reasons = _open_reasons(stored, coverage, triage)
    return {"schema_version": 1, "kind": "observer_status", "policy": policy.summary(),
            "status": "incomplete" if reasons else "complete", "reasons": sorted(reasons),
            "registry": _visible_registry(stored), "held": _held(stored), "coverage": coverage,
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
        answer = _verify(_decode(_read_private(options.candidate)), Evidence())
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
    answer = actions[options.command]()
    _require_mapped(answer)
    return answer


def _exit_code(command: str, answer: Json) -> int:
    status = answer["status"]
    if status in _EXIT_CODES:
        return _EXIT_CODES[status]
    if command == "start-effect":  # Only a new record permits the effect.
        return 0 if status == "saved" else 3 if status in _UNAVAILABLE else 1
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
