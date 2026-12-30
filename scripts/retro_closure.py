"""Prove from retained evidence that one finalization was accepted.

The verifier completes, repeats and repairs nothing. It trusts only the exact response of a
finish, or the finalization receipt that a delivery record holds. A journal, a marker, an
archive or a tracked record alone never proves a finish.

The caller supplies the reader of the evidence, which limits size and access. A proof shows
that the evidence agrees with itself. It repeats the project and task ID of the candidate, and
the caller compares `task_path` with its own mapping.

A proof does not show:
- who wrote the evidence;
- that a recorded commit, tree, branch or changed file exists in Git, that one commit contains
  another, or that the recorded knowledge index had the content of its commit;
- that the target branch was where a receipt observed it before or after a merge;
- in standalone mode, that the state file has the exact bytes of the finish, because only its normalized
  text is bound. In managed mode the receipt holds the exact digest, and only line endings can differ;
- that the answer repeats every other field of its journal: the proof takes them from the journal. The
  `repositories` of the finish are such a copy and are not compared with the pull requests of the delivery;
- that a closure holds every file that it should: whether Git tracked an archived file or the finalization
  record is not recorded, and neither is the text that an owner committed before the finish. A shared
  file can be missing from a rebuilt closure, because the later base may already hold its text;
- that a value is genuine which only one place records, such as the time of a merge, the texts of a
  rebuilt closure or an additional field;
- that the history agrees with itself. Refused requests, superseded plans and the closure attempts before
  the last one do not decide the result. They are compared with their pull request and their publication,
  but their tips, trees, changed files and texts can contradict each other or a receipt;
- that the testing policy was met: the `testing_*` fields and each `candidate_digest` are not compared;
- that the reviewer of a rebuilt closure recorded none of its changes.

Four genuine records are `provisional` on purpose. A rebuilt closure is, if the clock of the host was so
far behind the local one that its merge seems older than its review. A delivery whose draft was revised
without a recorded write is, because only the first version of the controller accepted that. The first
closure of a delivery in a workspace is, if it starts after the accepted tip, because an earlier version of
the controller did not refuse that. And a closure is, if a changed knowledge file has no row in it because
the finish only undid the line endings that a Git filter wrote into the checkout.
"""
from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import asdict, fields
from datetime import datetime, timezone
from enum import StrEnum
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile
from typing import Any, NamedTuple, cast

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from delivery_cleanup import MANIFEST, MANIFEST_LIMIT
from delivery_closure import check_review, marker_is_complete
from delivery_controller import Checkpoints
from delivery_git import Entry, Pull
from delivery_knowledge import OPERATIONS
from delivery_state import (OID, RECORD_LIMIT, STAGES, TIMESTAMP, Binding, Blocked, Lease, is_unresolved,
                            load_filed_record)
from finalization_archive import LINK_FILES, validate_journal_document
from finalization_record import record_path
from finalization_support import (Refusal, current_state_lines, digest, encoded, normalized_state, pairs_unique,
                                  reject_constant)

Json = dict[str, Any]
Reader = Callable[[str], bytes]

NESTING_LIMIT = 64
PAST = "2000-01-01T00:00:00Z"  # earlier than every review, so that `check_review` does not depend on the clock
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
    last_time: datetime | None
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


def _finite(text: str) -> float:
    """Read a number. One beyond the range would become an infinity that JSON cannot repeat."""
    value = float(text)
    if not math.isfinite(value):
        raise ValueError("a number is beyond the range")
    return value


def _parse(data: bytes, invalid: Reason, limit: int = RECORD_LIMIT) -> Json:
    """Decode one bounded JSON object without duplicate keys, infinite numbers or extreme nesting."""
    _need(len(data) <= limit, invalid)
    try:
        document = json.loads(data.decode("utf-8"), object_pairs_hook=pairs_unique, parse_constant=reject_constant,
                              parse_float=_finite)
    except (Refusal, ValueError, RecursionError) as error:
        raise Unresolved(invalid) from error
    _need(isinstance(document, dict) and _is_shallow(document), invalid)
    return document


def _is_same(value: Any, expected: Any) -> bool:
    """Compare as JSON, where a number is no truth value. In Python 1 equals True."""
    return json.dumps(value, sort_keys=True) == json.dumps(expected, sort_keys=True)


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
    document = _parse(manifest.data, Reason.RECORD_INVALID, MANIFEST_LIMIT)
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


def _recorded_times(value: Any) -> Iterator[Any]:
    """Return every recorded time. The writers of the journal end the names of all their times in `_at`."""
    if isinstance(value, dict):
        yield from (item for name, item in value.items() if name.endswith("_at") and item is not None)
        value = list(value.values())
    if isinstance(value, list):
        for item in value:
            yield from _recorded_times(item)


def _last_time(document: Json) -> datetime | None:
    """Return the latest recorded time, or None when one of them cannot be read."""
    try:
        return max(map(_aware, _recorded_times(document)))
    except (AttributeError, OverflowError, TypeError, ValueError):
        return None


def _has_knowledge_index(document: Json, root: Path) -> bool:
    """Require the index of the integrated tip for knowledge files. The index entries themselves need Git."""
    if not document.get("knowledge_files"):
        return True
    head = document.get("knowledge_indexes", {}).get(str(root), {}).get("head")
    tips = [row.get("integration", {}).get("tip") for row in document["repositories"] if row.get("path") == str(root)]
    return isinstance(head, str) and tips == [head]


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
        for row in observed:
            _aware(row["observed_at"])
        indexed = _has_knowledge_index(document, root)
    except OSError as error:
        raise Unresolved(Reason.EVIDENCE_UNAVAILABLE) from error
    except (Refusal, ValueError, TypeError, AttributeError, KeyError, OverflowError) as error:
        raise Unresolved(Reason.JOURNAL_INVALID) from error
    _need(indexed and isinstance(document.get("manifest"), dict)
          and isinstance(document.get("original_state_sha256"), str), Reason.JOURNAL_INVALID)
    _need(document.get("complete") is True, Reason.JOURNAL_INCOMPLETE)
    return Journal(source, document, created_at, _last_time(document), task, spec, original_spec)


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


def _check_receipt(receipt: Json, journal: Journal) -> None:
    """Compare what the delivery added to the answer from the journal."""
    _need(receipt.get("spec_original") == journal.document["spec_original"], Reason.IDENTITY_MISMATCH)
    _need(_is_same(receipt.get("archive_intent"), journal.document.get("archive_intent", {})),
          Reason.OUTCOME_MISMATCH)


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


def _bound_state(read_bytes: Reader, path: str | None, journal: Journal, final: Any) -> Evidence:
    """Bind the state file of any checkout to the bytes that the journal recorded for the task.

    A delivery also recorded the digest of the finished file as `final`. Only a checkout that translates
    line endings gives other bytes.
    """
    _need(path is None or path.endswith(f"/{journal.task_path}/state.md"), Reason.IDENTITY_MISMATCH)
    state = _read(read_bytes, "state", path, Reason.STATE_MISSING)
    try:
        # The journal digest covers the text with translated line endings.
        text = state.data.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
    except UnicodeError as error:
        raise Unresolved(Reason.STATE_CHANGED) from error
    _need(_has_active_marker(text), Reason.MARKER_INCOMPLETE)
    _need(digest(normalized_state(text)) == journal.document["original_state_sha256"], Reason.STATE_CHANGED)
    _need(final is None or final in (state.digest, digest(text.encode())), Reason.STATE_CHANGED)
    return state


# The delivery


class RetainedLease:
    """Give a retained record to the delivery controller, whose own rules then name the expected values.

    Nothing is locked or stored. `begun` holds the intents that the controller would record.
    """

    def __init__(self, record: Json) -> None:
        identity = record["identity"]
        root = Path(record["root"])
        self.binding = Binding(root, root, identity["origin"], identity["spec"], identity["base"],
                               record["starting_tip"], record["original_digest"], record["original_blob"],
                               identity.get("repository_id"), identity.get("run"))
        self.record = record
        self.begun: dict[str, Json] = {}
        self.locks = self

    def read(self) -> Json:
        return dict(self.record)

    def write(self, record: Json) -> None:
        """Keep the retained record as it is."""

    def begin(self, stage: str, intent: Json) -> None:
        self.begun[stage] = intent

    def release_integration(self) -> None:
        """Hold no lock."""


def _agrees(document: Any, expected: Json) -> bool:
    """Tell whether a document has every expected value. An absent field agrees with nothing."""
    return isinstance(document, dict) and all(name in document and _is_same(document[name], value)
                                              for name, value in expected.items())


def _is_oid(value: Any) -> bool:
    return isinstance(value, str) and OID.fullmatch(value) is not None


def _is_merge(pull: Json) -> bool:
    """Tell whether a receipt names the time and the commit of a merge."""
    try:
        _aware(pull["merged_at"])
    except (AttributeError, OverflowError, ValueError):
        return False
    return _is_oid(pull["merge_commit"])


def _is_ready(pull: Pull) -> bool:
    return type(pull.number) is int and pull.number > 0 and _is_text(pull.branch) and _is_oid(pull.head)


def _pull_fields(receipt: Json) -> Json:
    return {field.name: receipt[field.name] for field in fields(Pull)}


def _readiness_values(development: Json, binding: Binding, stack: tuple[Entry, ...]) -> Iterator[tuple[Any, Json]]:
    """Name what the accepted readiness repeats from the stack."""
    readiness = development["readiness"]
    yield readiness, {"command": "pre-review", "status": "ready", "resolution": {
        "task_path": development["task"], "spec_path": str(binding.root / binding.spec)}}
    repository, = readiness["repositories"]
    yield repository, {"path": str(binding.root), "base_branch": binding.base}
    entries = {entry.pull.number: entry for entry in stack}
    numbers = []
    for candidate in repository["candidates"]:
        prefix, _, number = candidate["pr"].rpartition("/")
        entry = entries[int(number)]
        numbers.append(entry.pull.number)
        yield {"url": f"{prefix}/{number}".casefold()}, {
            "url": f"https://github.com/{binding.origin}/pull/{entry.pull.number}".casefold()}
        yield candidate, {"branch": entry.pull.branch, "original_tip": entry.pull.head, "base_commit": entry.point}
        yield candidate["pr_receipt"], {"state": "OPEN", "base_ref": entry.pull.base, "head_sha": entry.pull.head}
    # Several parts of a task can name one pull request.
    yield {"order": list(dict.fromkeys(numbers))}, {"order": list(entries)}


def _operation_values(record: Json, stage: str, known: dict[int, Json], base: str) -> Iterator[tuple[Any, Json]]:
    """Name what the requests that the provider refused repeat from their pull requests."""
    for row in record.get("recovered_errors", []):
        operation = row.get("operation")
        if operation is not None and (operation["stage"] == "closure") is (stage == "closure"):
            yield operation, {"stage": stage, **known[operation["number"]], "target": base}


def _outside_values(intent: Json, merge: Json, tip: str) -> Iterator[tuple[Any, Json]]:
    """Name what a merge outside the delivery repeats. An intent that the delivery began itself has no mark."""
    if "external" in intent:
        yield intent, {"external": True, "target_tip": tip}
    if "external" in intent or "external" in merge:
        yield merge, {"external": True}


def _record_name(finish: Json, root: Path) -> str:
    return record_path(root, Path(finish["resolution"]["task_path"]).name).relative_to(root).as_posix()


def _finish_values(finish: Json, root: Path) -> Iterator[tuple[Any, Json]]:
    """Name what the accepted finish repeats within itself."""
    yield finish, {"id": Path(finish["journal_path"]).parent.name}
    if "knowledge_baseline" in finish:
        inventory = {row["path"] for row in finish.get("knowledge_files", [])}
        yield {"paths": sorted(finish["knowledge_baseline"])}, {"paths": sorted(inventory)}
    # A repeated answer of the helper names neither the record nor its file.
    if "finalization_record" in finish or "untracked_files" in finish:
        name = _record_name(finish, root)
        yield finish["finalization_record"], {"path": name}
        yield finish, {"untracked_files": [name]}


def _receipt_values(record: Json, delivery: Checkpoints, stack: tuple[Entry, ...]) -> Iterator[tuple[Any, Json]]:
    """Name every repeated value up to the finalization: a document and what it must repeat."""
    binding, begun = delivery.binding, cast(RetainedLease, delivery.lease).begun
    draft, development, *merges, final, _ = record["receipts"]
    delivery.begin_draft()
    delivery.begin_finalization()
    review = draft["evidence"]
    yield draft["intent"], begun["draft"]
    yield review, {"spec": binding.spec, "original_digest": binding.original_digest,
                   "verdict": "READY FOR DEVELOPMENT"}
    # A draft changes only its own specification, and an untracked one is no tracked change.
    admitted = [binding.spec] if review["admitted_paths"] and binding.original_blob is not None else []
    yield review, {"admitted_paths": admitted}
    # Without a revision the draft keeps its original bytes.
    write = draft["intent"].get("write", {"after": binding.original_digest})
    yield write, {"after": review["reviewed_digest"]}
    yield development["intent"], {"spec": binding.spec, "base": binding.base,
                                  "reviewed_digest": review["reviewed_digest"],
                                  "draft_receipt": review["review_evidence"]}
    yield record, {"starting_tip": stack[0].point,
                   "spec_current": os.path.relpath(final["evidence"]["resolution"]["spec_path"], binding.root)}
    yield from _readiness_values(development["evidence"], binding, stack)
    parent, earlier, tip = binding.base, [], binding.starting_tip
    for entry, row in zip(stack, merges, strict=True):
        pull, merge = entry.pull, row["evidence"]
        same = {name: getattr(pull, name) for name in ("repository", "number", "branch", "head")}
        yield asdict(pull), {"repository": binding.origin, "base": parent, "state": "open", "draft": False}
        yield asdict(entry), {"target": binding.base, "predecessors": tuple(earlier)}
        yield row["intent"], {"number": pull.number, "head": pull.head, "original_base": pull.base,
                              "destination": binding.base}
        yield merge, {**same, "base": binding.base, "state": "merged", "draft": False,
                      "accepted_target": merge["merge_commit"]}
        yield merge, {"retarget": row["intent"].get("retarget")}
        yield from _outside_values(row["intent"], merge, tip)
        if "merged" in row["intent"]:
            yield row["intent"]["merged"], _pull_fields(merge)
        # Only a merge outside the delivery needs no receipt for its new base.
        if merge["retarget"] is not None or pull.base != binding.base and merge.get("external") is not True:
            yield merge["retarget"], {**same, "base": binding.base, "state": "open", "draft": False}
        parent, tip = pull.branch, merge["accepted_target"]
        earlier.append((pull.number, pull.head))
    yield final["intent"], begun["finalization"]
    yield from _finish_values(final["evidence"], binding.root)
    rows = {row["intent"]["number"]: row["intent"] for row in merges}
    for plan in record.get("superseded_plans", []):
        if "publication" not in plan:
            # Only the tip and its tree change with a new plan. A retarget can follow the plan.
            fixed = {name for name in plan if name not in ("target_tip", "expected_tree")}
            yield plan, {name: rows[plan["number"]][name] for name in fixed | {"head", "original_base", "destination"}}
    yield from _operation_values(record, "integration", {
        entry.pull.number: {"repository": entry.pull.repository, "branch": entry.pull.branch,
                            "head": entry.pull.head, "original_base": entry.pull.base}
        for entry in stack}, binding.base)


def _moves(finish: Json, root: Path) -> Iterator[tuple[str, str, bool]]:
    """Name each file that the archive moves: its old and new path, and whether its text stays the same."""
    resolution, links = finish["resolution"], finish.get("archive_intent", {}).get("moving_links", [])
    relinked = {(row["kind"], row["name"]) for row in links}
    old, new = (os.path.relpath(resolution[name], root) for name in ("original_task_path", "task_path"))
    for name in finish["manifest"]["task_files"]:
        yield f"{old}/{name}", f"{new}/{name}", name != "state.md" and ("task", name) not in relinked
    source, target = (os.path.relpath(path, root) for path in (finish["spec_original"], resolution["spec_path"]))
    if source != target:
        yield source, target, "spec" not in {kind for kind, _ in relinked}


def _linked_files(finish: Json) -> set[str]:
    """Name the files whose links the finish moved."""
    return {row["path"] for row in finish.get("archive_intent", {}).get("current_links", [])}


def _shared_files(finish: Json, *, rebuilt: bool) -> set[str]:
    """Name the shared files, which a rebuilt closure renders again on a later base."""
    return {*OPERATIONS, *LINK_FILES, *_linked_files(finish)} if rebuilt else set()


def _delta_values(delta: list[Json], finish: Json, root: Path, *, rebuilt: bool) -> Iterator[tuple[Any, Json]]:
    """Name what the changed files of a closure repeat from the finish and from each other.

    A rebuilt closure renders all shared files again on a later base, so any of them can change, and none
    must start as the finish saw it. The base may not change the other files.
    """
    rows = {row["path"]: row for row in delta}
    yield {"paths": [row["path"] for row in delta]}, {"paths": sorted(rows)}
    for source, target, same in _moves(finish, root):
        if source in rows or target in rows:
            gone, added = rows.pop(source), rows.pop(target)
            mode, text = gone["before"]
            yield gone, {"after": None}
            yield added, {"before": None, "after": [mode, text if same else added["after"][1]]}
    if "finalization_record" in finish and _record_name(finish, root) in rows:
        added = rows.pop(_record_name(finish, root))
        yield added, {"before": None, "after": ["100644", added["after"][1]]}
    shared = _shared_files(finish, rebuilt=rebuilt)
    known = {row["path"] for row in finish.get("knowledge_changes", [])} | _linked_files(finish) | shared
    yield {"unknown": sorted(rows.keys() - known)}, {"unknown": []}
    baseline = finish.get("knowledge_baseline", {})
    for path, row in rows.items():
        yield row, {"after": [row["before"][0], row["after"][1]]}
        if path in baseline and path not in shared:
            yield row, {"before": baseline[path]}


def _missing_values(delta: list[Json], finish: Json, root: Path, *, rebuilt: bool) -> Iterator[tuple[Any, Json]]:
    """Name the knowledge files that a closure must change.

    A later base can already hold the new text of a shared file. The controller refuses a base that changed
    another file of the finish, so a rebuilt closure still changes that one.
    """
    index = finish.get("knowledge_indexes", {}).get(str(root), {})
    # An owner can commit the new texts before the finish. The index then moves, and only Git shows the texts.
    if any(earlier[str(root)]["head"] != index["head"] for earlier in finish.get("knowledge_index_history", [])):
        return
    first: dict[str, str] = {}
    last: dict[str, str] = {}
    for row in [*finish.get("knowledge_changes", []), *finish.get("archive_intent", {}).get("current_links", [])]:
        first.setdefault(row["path"], row["before_sha256"])
        last[row["path"]] = row["after_sha256"]
    baseline = finish.get("knowledge_baseline", {})
    written = {path for path in first if first[path] != last[path] and baseline.get(path) is not None}
    required = written - _shared_files(finish, rebuilt=rebuilt)
    yield {"missing": sorted(required - {row["path"] for row in delta})}, {"missing": []}


def _plan_values(plan: Json, target: Json) -> Iterator[tuple[Any, Json]]:
    """Name what one closure plan repeats within itself."""
    publication = plan["publication"]
    yield publication, target
    if "merge" in plan:
        yield plan["merge"], {"head": plan["head"]}
        if plan["merge"]["tip"] == publication["parent"]:
            yield plan["merge"], {"tree": publication["tree"]}


def _attempt_values(record: Json, intent: Json, target: Json) -> Iterator[tuple[Any, Json]]:
    """Name what the attempts, the earlier plans and the refused requests repeat of the closures."""
    publication, base = intent["publication"], target["base"]
    names = ("branch", "parent", "tree")
    last = {"state": "published", **intent["merge"], **{name: publication[name] for name in names}}
    del last["tip"]
    finish = record["receipts"][-2]["evidence"]
    replacements = finish.get("knowledge_delta_replacements", [])
    # The record of an earlier controller lists no attempts.
    attempts = record.get("closure_attempts", [{**last, "replacements": replacements}])
    *earlier, current = attempts
    yield current, last
    yield from ((attempt, {"state": "superseded"}) for attempt in earlier)
    yield {"superseded_at": current.get("superseded_at")}, {"superseded_at": None}
    yield from _delta_values(intent["delta"], finish, Path(record["root"]), rebuilt=bool(earlier))
    yield from _missing_values(intent["delta"], finish, Path(record["root"]), rebuilt=bool(earlier))
    if not earlier:
        # Whoever rebuilds a closure can choose other texts.
        yield {"replacements": current.get("replacements", [])}, {"replacements": replacements}
    if earlier or "workspace" in record:
        yield intent, {"tip": publication["parent"]}
    branches = {attempt["branch"]: attempt for attempt in attempts}
    for plan in record.get("superseded_plans", []):
        if "publication" not in plan:
            continue
        attempt = branches[plan["publication"]["branch"]]
        yield from _plan_values(plan, target)
        yield plan["publication"], {name: attempt[name] for name in names}
        yield attempt, {name: plan[name] for name in ("head",) if name in plan}
        yield attempt, {name: plan["merge"][name] for name in ("number",) if "merge" in plan}
        if attempt is current:
            yield plan, {"tip": intent["tip"], "delta": intent["delta"]}
    yield from _operation_values(record, "closure", {
        attempt["number"]: {"repository": target["repository"], "branch": attempt["branch"],
                            "head": attempt["head"], "original_base": base} for attempt in attempts}, base)


def _closure_values(record: Json, delivery: Checkpoints) -> Iterator[tuple[Any, Json]]:
    """Name every repeated value of the closure: a document and what it must repeat."""
    intent, closure = record["receipts"][-1]["intent"], record["receipts"][-1]["evidence"]
    if closure["outcome"] == "verified-no-op":
        yield intent, {"tip": closure["tip"], "delta": []}
        yield from _missing_values([], record["receipts"][-2]["evidence"], Path(record["root"]), rebuilt=False)
        return
    target = {"repository": delivery.binding.origin, "base": delivery.binding.base}
    yield closure, {**target, "outcome": "published", "state": "merged", "draft": False}
    yield intent["merge"], {"number": closure["number"], "head": closure["head"]}
    if "merged" in intent:
        yield intent["merged"], _pull_fields(closure)
    yield from _plan_values(intent, target)
    yield from _attempt_values(record, intent, target)


def _has_whole_receipts(record: Json, delivery: Checkpoints) -> bool:
    """Tell whether every stage has its receipt, once and in order, and none contradicts another one."""
    count = len(_stage_receipts(record, "integration"))
    if [row["stage"] for row in record["receipts"]] != ["draft", "development", *["integration"] * count,
                                                        "finalization", "closure"]:
        return False
    stack = delivery.frozen_stack()
    return (all(_agrees(document, expected) for document, expected in _receipt_values(record, delivery, stack))
            and _is_text(record["receipts"][0]["evidence"]["reviewed_digest"])
            and bool(record["receipts"][0]["evidence"]["review_evidence"].strip())
            and all(_is_ready(entry.pull) and _is_oid(entry.point) and entry.changes for entry in stack)
            and len({entry.pull.number for entry in stack}) == len(stack)
            and len({delivery.binding.base, *(entry.pull.branch for entry in stack)}) == len(stack) + 1
            and all(map(_is_merge, _stage_evidence(record, "integration"))))


def _is_confirmed(record: Json, delivery: Checkpoints) -> bool:
    """Tell whether the closure changed nothing, or is the merged pull request of its own intent."""
    intent, closure = record["receipts"][-1]["intent"], record["receipts"][-1]["evidence"]
    if not all(_agrees(document, expected) for document, expected in _closure_values(record, delivery)):
        return False
    if closure["outcome"] == "verified-no-op":
        return _is_oid(closure["tip"])
    pull = Pull(**_pull_fields(closure))
    delivery.check_closure_pull(intent, pull)
    return (bool(intent["delta"]) and _is_ready(pull) and _is_merge(closure)
            and _are_distinct(record, delivery) and _is_reviewed(record, delivery))


def _are_distinct(record: Json, delivery: Checkpoints) -> bool:
    """Tell whether no closure attempt reuses a branch or a pull request of the delivery."""
    pulls = [entry.pull for entry in delivery.frozen_stack()]
    # The last attempt repeats the closure. An earlier controller recorded only this one.
    rows = [*record.get("closure_attempts", [])[:-1], record["receipts"][-1]["evidence"]]
    branches = [delivery.binding.base, *(pull.branch for pull in pulls), *(row["branch"] for row in rows)]
    numbers = [*(pull.number for pull in pulls), *(row["number"] for row in rows if row["number"] is not None)]
    return len(set(branches)) == len(branches) and len(set(numbers)) == len(numbers)


def _is_reviewed(record: Json, delivery: Checkpoints) -> bool:
    """Tell whether a rebuilt closure has the review that the delivery required, and whether a recorded one passed."""
    attempts = record.get("closure_attempts", [])
    if delivery.needs_review(attempts):
        return False
    if attempts and attempts[-1].get("review") is not None:
        review, merged_at = attempts[-1]["review"], record["receipts"][-1]["evidence"]["merged_at"]
        # The recorded merge bounds the time of the review. Only Git names the authors of the changes.
        check_review({**review, "observed_at": PAST}, attempts[-1]["tree"], set())
        return _aware(review["observed_at"]) <= _aware(merged_at)
    return True


def _holds(check: Callable[[], bool]) -> bool:
    """Run a check of a record whose parts can be absent or of another type."""
    try:
        return check()
    except (Blocked, AttributeError, IndexError, KeyError, OverflowError, TypeError, ValueError):
        return False


def _open_cause(record: Json) -> str | None:
    """Return why the evidence of a delivery is not whole, or None when it is."""
    if record["stage"] != "complete" or is_unresolved(record):
        return "stage_open"
    try:
        lease = RetainedLease(record)
    except (KeyError, TypeError):
        return "receipt_missing"
    delivery = Checkpoints(lease.binding, cast(Lease, lease))
    if not _holds(lambda: _has_whole_receipts(record, delivery)):
        return "receipt_missing"
    if not _holds(lambda: _is_confirmed(record, delivery)):
        return "closure_unconfirmed"
    if not _holds(lambda: _is_same(record["terminal_report"], delivery.report())):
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


def _is_later_time(value: Any, earlier: datetime | None) -> bool:
    try:
        return earlier is not None and TIMESTAMP.fullmatch(value) is not None and _aware(value) > earlier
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
        _check_receipt(finish.answer, journal)
    final = None if finish.record is None else str(finish.answer.get("final_state_sha256"))
    state = _bound_state(read_bytes, candidate["state"], journal, final)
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
