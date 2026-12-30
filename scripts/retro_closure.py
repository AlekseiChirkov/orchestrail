"""Prove from retained evidence that one finalization was accepted.

The verifier completes, repeats and repairs nothing. It trusts only the exact response of a
finish, or the finalization receipt that a delivery record holds. A journal, a marker, an
archive or a tracked record alone never proves a finish.

The caller supplies the reader of the evidence, which limits size and access. A proof shows
that the evidence agrees with itself. It does not show who wrote the evidence, and it repeats
the project and task ID of the candidate: the caller compares `task_path` with its own mapping.
"""
from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone
from enum import StrEnum
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from typing import Any, NamedTuple

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from delivery_cleanup import MANIFEST
from delivery_closure import marker_is_complete
from delivery_state import OID, RECORD_LIMIT, STAGES, TIMESTAMP, Blocked, is_unresolved, load_filed_record
from finalization_archive import validate_journal_document
from finalization_support import (Refusal, current_state_lines, digest, encoded, normalized_state, pairs_unique,
                                  reject_constant)

Json = dict[str, Any]
Reader = Callable[[str], bytes]

NESTING_LIMIT = 64
SHA256 = re.compile(r"[0-9a-f]{64}")
MODES = ("standalone", "managed")
DECISIONS = ("defect", "reopened")
PARENT_STATUSES = ("open", "closed", None)
CANDIDATE_FIELDS = {"project_id", "task_id", "mode", "response", "delivery_record", "journal", "state",
                    "archives", "parent_run", "corrections"}
CORRECTION_FIELDS = {"correction_id", "decision", "finish_revision", "authority", "evidence_digest", "recorded_at"}
MANIFEST_ROW_FIELDS = {"path", "size", "sha256"}
CLOSURE_IDENTITY = ("id", "task_original", "spec_original", "created_at", "manifest", "snapshot_path")
# What a finish repeats from its journal, with the value that stands for an absent field.
REPEATED_FIELDS: tuple[tuple[str, Any], ...] = (("manifest", None), ("knowledge_changes", []), ("outcomes", {}))
RESOLVED_PATHS = (("task_path", "task_current"), ("original_task_path", "task_original"),
                  ("spec_path", "spec_current"))


class Reason(StrEnum):
    """Every cause that leaves a candidate unresolved."""

    FINISH_RESPONSE_MISSING = "finish_response_missing"
    FINISH_NOT_COMPLETE = "finish_not_complete"
    DRY_RUN_RESPONSE = "dry_run_response"
    JOURNAL_MISSING = "journal_missing"
    JOURNAL_CHANGED = "journal_changed"
    JOURNAL_INVALID = "journal_invalid"
    JOURNAL_INCOMPLETE = "journal_incomplete"
    OUTCOME_MISMATCH = "outcome_mismatch"
    STATE_MISSING = "state_missing"
    STATE_CHANGED = "state_changed"
    MARKER_INCOMPLETE = "marker_incomplete"
    RECORD_INVALID = "record_invalid"
    IDENTITY_MISMATCH = "identity_mismatch"
    RECEIPT_MISSING = "receipt_missing"
    CORRECTION_INVALID = "correction_invalid"
    EVIDENCE_UNAVAILABLE = "evidence_unavailable"


class Unresolved(Exception):
    """The evidence proves no accepted finish."""

    def __init__(self, reason: Reason) -> None:
        super().__init__(reason.value)
        self.reason = reason


def _need(condition: object, reason: Reason) -> None:
    if not condition:
        raise Unresolved(reason)


class Evidence(NamedTuple):
    """The exact bytes of one retained file and the place where they were read."""

    role: str
    path: str
    data: bytes

    @property
    def digest(self) -> str:
        return digest(self.data)

    def reference(self) -> Json:
        return {"role": self.role, "digest": self.digest, "path": self.path}


class Finish(NamedTuple):
    """What the helper answered, with the delivery record when a delivery accepted the answer."""

    source: Evidence
    answer: Json
    record: Json | None = None


class Journal(NamedTuple):
    """A complete journal that validated against its recorded project root."""

    source: Evidence
    document: Json
    created_at: datetime
    last_time: datetime
    task_path: str
    spec_path: str
    original_spec_path: str


# The candidate


def _is_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip()) and value.isprintable()


def _is_path(value: Any) -> bool:
    return _is_text(value) and os.path.isabs(value) and ".." not in Path(value).parts


def _is_parent_run(value: Any) -> bool:
    if value is None:
        return True
    if not isinstance(value, dict) or value.keys() != {"status", "reason"} or value["status"] not in PARENT_STATUSES:
        return False
    return _is_text(value["reason"]) or value["reason"] is None and value["status"] is not None


def _is_correction(value: Any) -> bool:
    return isinstance(value, dict) and value.keys() == CORRECTION_FIELDS and _is_text(value["correction_id"])


def _check_candidate(candidate: Any) -> None:
    """Refuse malformed input before anything is read."""
    if not isinstance(candidate, dict) or candidate.keys() != CANDIDATE_FIELDS:
        raise ValueError("a candidate needs exactly its documented fields")
    if not _is_text(candidate["project_id"]) or not _is_text(candidate["task_id"]):
        raise ValueError("a candidate needs a project ID and a task ID")
    if candidate["mode"] not in MODES:
        raise ValueError("the mode of a candidate is standalone or managed")
    if any(candidate[name] is not None and not _is_path(candidate[name])
           for name in ("response", "delivery_record", "journal", "state")):
        raise ValueError("a path of a candidate is absolute or null")
    if candidate["delivery_record" if candidate["mode"] == "standalone" else "response"] is not None:
        raise ValueError("a standalone candidate has only a response, a managed one only a delivery record")
    if not isinstance(candidate["archives"], list) or not all(map(_is_path, candidate["archives"])):
        raise ValueError("the archives of a candidate are a list of absolute directories")
    if not _is_parent_run(candidate["parent_run"]):
        raise ValueError("a parent run is null or has a status and a reason, and an unknown status needs its reason")
    if not isinstance(candidate["corrections"], list) or not all(map(_is_correction, candidate["corrections"])):
        raise ValueError("the corrections of a candidate are a list of complete correction records")


# Reading


def _read(read_bytes: Reader, role: str, path: str | None, missing: Reason) -> Evidence:
    """Read one file. Only a proven absence is missing; every other failure is inconclusive."""
    if path is None:
        raise Unresolved(missing)
    try:
        return Evidence(role, path, read_bytes(path))
    except FileNotFoundError as error:
        raise Unresolved(missing) from error
    except OSError as error:
        raise Unresolved(Reason.EVIDENCE_UNAVAILABLE) from error


def _is_shallow(document: Any) -> bool:
    level = [document]
    for _ in range(NESTING_LIMIT):
        level = [child for item in level if isinstance(item, (dict, list))
                 for child in (item.values() if isinstance(item, dict) else item)]
        if not level:
            return True
    return False


def _parse(data: bytes, invalid: Reason) -> Json:
    """Decode one bounded JSON object without duplicate keys, constants or extreme nesting."""
    _need(len(data) <= RECORD_LIMIT, invalid)
    try:
        document = json.loads(data.decode("utf-8"), object_pairs_hook=pairs_unique, parse_constant=reject_constant)
    except (Refusal, ValueError, RecursionError) as error:
        raise Unresolved(invalid) from error
    _need(isinstance(document, dict) and _is_shallow(document), invalid)
    return document


def _is_version_one(value: Any) -> bool:
    return type(value) is int and value == 1


# The accepted finish


def _check_accepted(answer: Json) -> None:
    """Require an accepted completion. A dry run reports a complete journal as `ready`."""
    _need(answer.get("command") == "finish", Reason.FINISH_NOT_COMPLETE)
    _need(answer.get("status") != "ready", Reason.DRY_RUN_RESPONSE)
    _need(answer.get("status") == "complete" and answer.get("complete") is True, Reason.FINISH_NOT_COMPLETE)


def _standalone_finish(read_bytes: Reader, path: str | None) -> Finish:
    source = _read(read_bytes, "response", path, Reason.FINISH_RESPONSE_MISSING)
    answer = _parse(source.data, Reason.RECORD_INVALID)
    _check_accepted(answer)
    _need(_is_version_one(answer.get("schema_version")), Reason.RECORD_INVALID)
    return Finish(source, answer)


def _filed_record(source: Evidence) -> Json:
    """Apply the checks of the delivery to the bytes that were read, under their own file name."""
    _parse(source.data, Reason.RECORD_INVALID)
    try:
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory) / Path(source.path).name
            copy.write_bytes(source.data)
            record = load_filed_record(copy)
    except Blocked as error:
        raise Unresolved(Reason.RECORD_INVALID) from error
    except OSError as error:
        raise Unresolved(Reason.EVIDENCE_UNAVAILABLE) from error
    _need(all(isinstance(row, dict) and row.get("stage") in STAGES and isinstance(row.get("evidence"), dict)
              for row in record["receipts"]), Reason.RECORD_INVALID)
    return record


def _stage_receipts(record: Json, stage: str) -> list[Json]:
    return [row for row in record["receipts"] if row["stage"] == stage]


def _stage_evidence(record: Json, stage: str) -> list[Json]:
    return [row["evidence"] for row in _stage_receipts(record, stage)]


def _managed_finish(read_bytes: Reader, path: str | None) -> Finish:
    source = _read(read_bytes, "delivery_record", path, Reason.RECEIPT_MISSING)
    record = _filed_record(source)
    receipts = _stage_evidence(record, "finalization")
    _need(receipts, Reason.RECEIPT_MISSING)
    _need(len(receipts) == 1, Reason.RECORD_INVALID)
    _check_accepted(receipts[0])
    # Receipts of earlier deliveries hold no version.
    _need(_is_version_one(receipts[0].get("schema_version", 1)), Reason.RECORD_INVALID)
    return Finish(source, receipts[0], record)


# The journal


def _manifest_rows(manifest: Evidence) -> tuple[Any, dict[str, Json]]:
    """Return the worktree of an archive and its listed files."""
    document = _parse(manifest.data, Reason.RECORD_INVALID)
    rows = document.get("files")
    _need(_is_version_one(document.get("schema_version")) and isinstance(rows, list)
          and all(isinstance(row, dict) and row.keys() == MANIFEST_ROW_FIELDS and isinstance(row["path"], str)
                  and type(row["size"]) is int and isinstance(row["sha256"], str) for row in rows),
          Reason.RECORD_INVALID)
    listed = {row["path"]: row for row in rows}
    _need(len(listed) == len(rows), Reason.RECORD_INVALID)
    return document.get("worktree"), listed


def _archived_journal(read_bytes: Reader, root: Path, name: str, archives: list[str]) -> list[Evidence]:
    """Return the journal and the manifests that list it.

    Archives that contradict each other are not ordered by their names, because no name proves
    which bytes the finish accepted.
    """
    journals, manifests, foreign = [], [], False
    for directory in sorted(set(archives)):
        manifest = _read(read_bytes, "archive_manifest", str(Path(directory) / MANIFEST), Reason.EVIDENCE_UNAVAILABLE)
        worktree, listed = _manifest_rows(manifest)
        if worktree != str(root):
            foreign = True
        elif name in listed:
            journal = _read(read_bytes, "journal", str(Path(directory) / name), Reason.JOURNAL_MISSING)
            _need((len(journal.data), journal.digest) == (listed[name]["size"], listed[name]["sha256"]),
                  Reason.JOURNAL_CHANGED)
            journals.append(journal)
            manifests.append(manifest)
    _need(journals, Reason.IDENTITY_MISMATCH if foreign else Reason.JOURNAL_MISSING)
    _need(len({journal.data for journal in journals}) == 1, Reason.JOURNAL_CHANGED)
    return [journals[0], *manifests]


def _find_journal(read_bytes: Reader, candidate: Json, recorded: Any) -> list[Evidence]:
    """Read the journal at its recorded place, and in an archive only when that place is empty."""
    _need(_is_path(recorded) and candidate["journal"] in (None, recorded), Reason.IDENTITY_MISMATCH)
    path = Path(recorded)
    # <root>/.ai/context/finalization/<id>/journal.json
    _need(len(path.parents) > 5, Reason.IDENTITY_MISMATCH)
    if candidate["journal"] is not None:
        try:
            return [_read(read_bytes, "journal", recorded, Reason.JOURNAL_MISSING)]
        except Unresolved as error:
            if error.reason is not Reason.JOURNAL_MISSING:
                raise
    root = path.parents[4]
    return _archived_journal(read_bytes, root, path.relative_to(root).as_posix(), candidate["archives"])


def _aware(value: Any) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("a recorded time has no offset")
    return parsed.astimezone(timezone.utc)


def _validated_journal(source: Evidence, recorded: Path) -> Journal:
    """Validate a journal for its recorded root, which may no longer exist."""
    document = _parse(source.data, Reason.JOURNAL_INVALID)
    root = recorded.parents[4]
    try:
        validate_journal_document(root, recorded, document)
        task, spec, original_spec = (Path(document[name]).relative_to(root).as_posix()
                                     for name in ("task_current", "spec_current", "spec_original"))
        created_at = _aware(document["created_at"])
        observed = [*document.get("command_attempts", []), *document.get("attestations", {}).values()]
        last_time = max([created_at, *(_aware(row["observed_at"]) for row in observed)])
    except OSError as error:
        raise Unresolved(Reason.EVIDENCE_UNAVAILABLE) from error
    except (Refusal, ValueError, TypeError, AttributeError, KeyError, OverflowError) as error:
        raise Unresolved(Reason.JOURNAL_INVALID) from error
    _need(isinstance(document.get("manifest"), dict) and isinstance(document.get("original_state_sha256"), str),
          Reason.JOURNAL_INVALID)
    _need(document.get("complete") is True, Reason.JOURNAL_INCOMPLETE)
    return Journal(source, document, created_at, last_time, task, spec, original_spec)


def _bound_journal(source: Evidence, answer: Json) -> Journal:
    """Bind the answer to the exact journal bytes, as the delivery controller does."""
    _need(source.digest == answer.get("revision"), Reason.JOURNAL_CHANGED)
    journal = _validated_journal(source, Path(answer["journal_path"]))
    _need(all(answer.get(name, absent) == journal.document.get(name, absent) for name, absent in REPEATED_FIELDS),
          Reason.OUTCOME_MISMATCH)
    resolution = answer.get("resolution")
    _need(isinstance(resolution, dict)
          and all(resolution.get(name) == journal.document[key] for name, key in RESOLVED_PATHS),
          Reason.IDENTITY_MISMATCH)
    return journal


def _check_record_identity(record: Json, journal: Journal) -> None:
    """Require a delivery record of the same checkout, specification and task."""
    task = journal.document["task_original"]
    receipt, = _stage_receipts(record, "finalization")
    _need(record.get("root") == journal.document["project_root"]
          and record["identity"].get("spec") == journal.original_spec_path
          and isinstance(receipt.get("intent"), dict) and receipt["intent"].get("task") == task
          and all(evidence.get("task") == task for evidence in _stage_evidence(record, "development")),
          Reason.IDENTITY_MISMATCH)


# The state file


def _has_active_marker(text: str) -> bool:
    """Require the marker that the delivery accepts, and that it stands outside every code fence."""
    if not marker_is_complete(text):
        return False
    try:
        lines, _, marker, _ = current_state_lines(text)
    except Refusal:
        return False
    return marker is not None and lines[marker].strip() == "- finalization: complete"


def _bound_state(read_bytes: Reader, path: str | None, journal: Journal) -> Evidence:
    """Bind the state file of any checkout to the bytes that the journal recorded for the task."""
    _need(path is None or path.endswith(f"/{journal.task_path}/state.md"), Reason.IDENTITY_MISMATCH)
    state = _read(read_bytes, "state", path, Reason.STATE_MISSING)
    try:
        # The journal digest covers the text with translated line endings.
        text = state.data.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
    except UnicodeError as error:
        raise Unresolved(Reason.STATE_CHANGED) from error
    _need(_has_active_marker(text), Reason.MARKER_INCOMPLETE)
    _need(digest(normalized_state(text)) == journal.document["original_state_sha256"], Reason.STATE_CHANGED)
    return state


# The delivery


def _is_merged(pull: Json) -> bool:
    commit = pull.get("merge_commit")
    return pull.get("state") == "merged" and isinstance(commit, str) and OID.fullmatch(commit) is not None


def _stack_is_merged(record: Json) -> bool:
    """Tell whether one development receipt has one merge receipt for each entry, in its order."""
    development, merges = (_stage_evidence(record, stage) for stage in ("development", "integration"))
    if len(development) != 1 or not merges or not all(map(_is_merged, merges)):
        return False
    try:
        numbers = [entry["pull"]["number"] for entry in development[0]["stack"]]
    except (KeyError, TypeError):
        return False
    return numbers == [row.get("number") for row in merges]


def _is_confirmed(closure: Json) -> bool:
    return closure.get("outcome") == "verified-no-op" or closure.get("outcome") == "published" and _is_merged(closure)


def _is_whole_report(report: Any, record: Json, closure: Json) -> bool:
    """Require the report that the delivery writes from exactly these receipts."""
    identity = record["identity"]
    expected = {"outcome": "complete", "stage": "complete", "finalization": "complete", "closure": closure,
                "integration_tip": _stage_evidence(record, "integration")[-1]["merge_commit"],
                "spec_original": identity.get("spec"), "target": identity.get("base"),
                "repository": identity.get("origin")}
    return isinstance(report, dict) and all(report.get(name) == value for name, value in expected.items())


def _open_cause(record: Json) -> str | None:
    """Return why the evidence of a delivery is not whole, or None when it is."""
    closures = _stage_evidence(record, "closure")
    if record["stage"] != "complete" or is_unresolved(record):
        return "stage_open"
    if not _stack_is_merged(record) or len(closures) != 1:
        return "receipt_missing"
    if not _is_confirmed(closures[0]):
        return "closure_unconfirmed"
    if not _is_whole_report(record.get("terminal_report"), record, closures[0]):
        return "terminal_report_incomplete"
    return None


def _delivery(record: Json | None) -> Json:
    if record is None:
        return {"status": "not_managed", "reason": None}
    if "abandonment" in record:
        return {"status": "abandoned", "reason": "delivery_abandoned"}
    cause = _open_cause(record)
    return {"status": "complete" if cause is None else "provisional", "reason": cause}


# Corrections and facts


def _is_later_time(value: Any, earlier: datetime) -> bool:
    try:
        return TIMESTAMP.fullmatch(value) is not None and _aware(value) > earlier
    except (TypeError, ValueError):
        return False


def _bound_corrections(corrections: list[Json], journal: Journal) -> list[Json]:
    """Accept corrections of this finish revision.

    The journal records no time of the finish itself, so a correction must be later than every
    time that the journal records.
    """
    for row in corrections:
        _need(row["decision"] in DECISIONS and _is_text(row["authority"])
              and row["finish_revision"] == journal.source.digest
              and isinstance(row["evidence_digest"], str) and SHA256.fullmatch(row["evidence_digest"])
              and _is_later_time(row["recorded_at"], journal.last_time), Reason.CORRECTION_INVALID)
    _need(len({row["correction_id"] for row in corrections}) == len(corrections), Reason.CORRECTION_INVALID)
    return sorted((dict(row) for row in corrections), key=lambda row: row["correction_id"])


def _closure_id(journal: Journal) -> str:
    """Identify a closure by what stays equal when its journal grows or its files move."""
    return digest(encoded({name: journal.document[name] for name in CLOSURE_IDENTITY}))


def _delivery_facts(record: Json) -> list[tuple[str, Json]]:
    facts = [("stage_receipt", row) for row in record["receipts"]]
    # The report is a fact only when it completes the delivery, so that the status never changes without a fact.
    if _open_cause(record) is None:
        facts.append(("terminal_report", record["terminal_report"]))
    if "abandonment" in record:
        facts.append(("abandonment", record["abandonment"]))
    return facts


def _facts(journal: Journal, record: Json | None, corrections: list[Json]) -> list[Json]:
    """Return what was proven, without paths, journal revision or parent run."""
    documents = [("command_attempt", row) for row in journal.document.get("command_attempts", [])]
    documents += [("correction", row) for row in corrections]
    documents += [] if record is None else _delivery_facts(record)
    found = {("closure", _closure_id(journal)), *((kind, digest(encoded(row))) for kind, row in documents)}
    return [{"kind": kind, "digest": value} for kind, value in sorted(found)]


# The proof


def _prove(candidate: Json, read_bytes: Reader) -> Json:
    if candidate["mode"] == "standalone":
        finish = _standalone_finish(read_bytes, candidate["response"])
    else:
        finish = _managed_finish(read_bytes, candidate["delivery_record"])
    source, *manifests = _find_journal(read_bytes, candidate, finish.answer.get("journal_path"))
    journal = _bound_journal(source, finish.answer)
    if finish.record is not None:
        _check_record_identity(finish.record, journal)
    state = _bound_state(read_bytes, candidate["state"], journal)
    corrections = _bound_corrections(candidate["corrections"], journal)
    evidence = [item.reference() for item in (finish.source, source, state, *manifests)]
    return {
        "schema_version": 1, "kind": "closure_proof",
        "project_id": candidate["project_id"], "task_id": candidate["task_id"], "mode": candidate["mode"],
        "spec_path": journal.spec_path, "task_path": journal.task_path,
        "finish": {"closure_id": _closure_id(journal),
                   "created_at": journal.created_at.isoformat().replace("+00:00", "Z"),
                   "revision": source.digest, "source_digest": finish.source.digest},
        "facts": _facts(journal, finish.record, corrections),
        "delivery": _delivery(finish.record),
        "parent_run": dict(candidate["parent_run"] or {"status": None, "reason": "not_observed"}),
        "corrections": corrections,
        "evidence": sorted(evidence, key=lambda item: (item["role"], item["path"])),
    }


def verify_candidate(candidate: Any, read_bytes: Reader) -> Json:
    """Return one closure proof, or the reason why the evidence proves no accepted finish.

    A malformed candidate raises `ValueError` before anything is read. The first failed check
    gives the reason.
    """
    _check_candidate(candidate)
    try:
        proof = _prove(candidate, read_bytes)
    except Unresolved as error:
        return {"status": "unresolved", "reasons": [error.reason.value], "proof": None}
    return {"status": "verified", "reasons": [], "proof": proof}
