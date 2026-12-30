#!/usr/bin/env python3
"""Select the runs of one delivery under signed authority and publish its report.

`check` verifies a private binding, its frozen evidence and a signed authority, and only then
names the exact project and run pairs that the retrospective loader may select. `publish`
verifies everything again, before and after it reads the loader's dataset from standard input,
and saves the report as an immutable revision that is linked to its predecessor.

Contents of run records reach this command only through the dataset. In a store it looks at no
more than names and metadata. A digest alone grants nothing: the signature must come from a key
in the registry that only an administrator can change. Removing or replacing that key revokes
the authority. The authority also attests who did the work and how far each claim reaches.

Exit codes: 0 for success, 2 for rejected input, 3 for a failure whose outcome is unknown.
Errors are fixed reason codes. They never contain a value from an argument or a file.
"""
from __future__ import annotations

import argparse
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
import errno
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
from typing import Any, BinaryIO, NamedTuple, NoReturn, TextIO
import unicodedata

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from atomic_filesystem import directory_path, install_publication_file, open_publication_file
import retro_delivery as delivery
import usage_telemetry_contract as contract
import usage_telemetry_ingest as ingest
import usage_telemetry_sources as sources

Json = dict[str, Any]
Verifier = Callable[[Json], bool]
PathCheck = Callable[[str], bool]

EXIT_CODES = {
    **dict.fromkeys(("arguments_rejected", "binding_rejected", "project_rejected",
                     "authority_rejected", "store_rejected", "evidence_rejected",
                     "evidence_unattested", "dataset_rejected", "reports_rejected",
                     "predecessor_rejected", "revision_conflict"), 2),
    **dict.fromkeys(("input_unavailable", "publication_failed", "output_failed",
                     "unexpected_failure"), 3)}
AUTHORITY_DOMAIN = b"orchestrail:delivery-authority:v1\0"
DATASET_LIMIT = 32 * 1024 * 1024
REPORT_LIMIT = 64 * 1024 * 1024
MAX_EVIDENCE_PARTS = 64

_OPERATIONS = ("check", "publish")
_OPTIONS = ("delivery", "project", "authority", "authority-key", "store")
_KEY_FIELDS = ("project_id", "task_id", "generation", "source_revision", "delivery_revision",
               "cutoff", "observation_end", "assignments", "expected_attempts",
               "inapplicable_flags")
_BINDING_FIELDS = {"schema_version", "kind", *_KEY_FIELDS, "spec", "mode", "closure_reference",
                   "workflow_revision", "project_root", "runs", "evidence", "report"}
_EXPENSE_LISTS = ("observed_attempts", "responses", "subtotals", "shared_expenses")
_EVIDENCE_LISTS = (*_EXPENSE_LISTS, "quality_revisions", "coverage_evidence", "waits")
_AUTHORITY_FIELDS = {"schema_version", "kind", "operations", "binding_sha256", "evidence_sha256",
                     "project_id", "store", "attestations", "signature"}
_DOCUMENT_FIELDS = {"schema_version", "kind", "revision", "predecessor_sha256", "binding_sha256",
                    "authority_sha256", "input_sha256", "runs", "report"}
_SIGNATURE = re.compile(r"(?:[0-9a-f]{512}|[0-9a-f]{768}|[0-9a-f]{1024})\Z")
_RUN_ID = re.compile(r"[0-9a-f]{8}\Z")
_ABSENT = (errno.ENOENT, errno.ENOTDIR, errno.ELOOP)


class Stop(Exception):
    """End the command with one of the fixed reason codes."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@contextmanager
def _rejecting(reason: str) -> Iterator[None]:
    """Turn every validation error into one reason that shows no detail."""
    try:
        yield
    except (ValueError, RecursionError):
        raise Stop(reason) from None


@contextmanager
def _failing(reason: str) -> Iterator[None]:
    try:
        yield
    except OSError:
        raise Stop(reason) from None


def _require(condition: bool) -> None:
    if not condition:
        raise ValueError("invalid input")


# Arguments

class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        raise Stop("arguments_rejected")


class _Once(argparse.Action):
    def __call__(self, parser: argparse.ArgumentParser, namespace: argparse.Namespace,
                 values: Any, option_string: str | None = None) -> None:
        if getattr(namespace, self.dest) is not None:
            parser.error("repeated option")
        setattr(namespace, self.dest, values)


def _parse_arguments(arguments: list[str]) -> argparse.Namespace:
    """Accept each option exactly once. Filters are unknown options, so they are rejected."""
    parser = _Parser(add_help=False, allow_abbrev=False)
    operations = parser.add_subparsers(dest="operation", required=True)
    for name in _OPERATIONS:
        operation = operations.add_parser(name, add_help=False, allow_abbrev=False)
        for option in (*_OPTIONS, *(("reports",) if name == "publish" else ())):
            operation.add_argument(f"--{option}", action=_Once, required=True)
    return parser.parse_args(arguments)


# Files and directories

def _identity(path: str) -> tuple[int, int] | None:
    try:
        info = os.stat(path)
    except OSError as error:
        if error.errno in _ABSENT:
            return None
        raise
    return info.st_dev, info.st_ino


def _identities(paths: Iterable[str]) -> set[tuple[int, int] | None]:
    return {_identity(path) for path in paths} - {None}


def _physical_places(path: str) -> Iterator[str]:
    """Yield the place that a path leads to and every directory above it."""
    current = os.path.realpath(path)
    yield current
    while (parent := os.path.dirname(current)) != current:
        current = parent
        yield current


def _runs(store: str, *name: str) -> str:
    return os.path.join(store, "runs", *name)


def _is_inside(path: str, roots: Iterable[str]) -> bool:
    """Compare directories by identity, so other spellings of one path are recognized."""
    protected = _identities(roots)
    return any(_identity(place) in protected for place in _physical_places(path))


def _is_in_store(path: str, stores: list[str]) -> bool:
    """Protect the stores as objects. The logger accepts a link as a store and as its runs.

    A directory that offers the runs of a store is that store under another name.
    """
    runs = _identities(_runs(store) for store in stores)
    return _is_inside(path, stores) or any(
        _identity(place) in runs or _identity(_runs(place)) in runs
        for place in _physical_places(path))


def _may_be_run(path: str, stores: list[str]) -> bool:
    """Recognize a file with a second name and the target of a linked run of the same name."""
    identity = _identity(path)
    return identity is not None and (
        os.stat(path).st_nlink > 1
        or identity in _identities(_runs(store, os.path.basename(path)) for store in stores))


def _shared_stores() -> list[str]:
    """Name the configured log store and the default one of this checkout."""
    default = str(Path(__file__).resolve().parents[1] / "logs")
    return [os.path.abspath(os.environ.get("ORCHESTRAIL_LOG_ROOT") or default), default]


def _read_private(path: str, is_unread: PathCheck, reason: str) -> bytes:
    """Read a private file once through its descriptor, but never one that may be a run."""
    with _failing("input_unavailable"), _rejecting(reason):
        _require(not is_unread(path))
        try:
            return ingest.cli._read_file(path, private=True)
        except sources.SourceReadError:
            raise Stop("input_unavailable") from None


def _parse(data: bytes) -> Any:
    value = contract.parse_json(data)
    contract._bounded_tree(value)
    return value


def _require_path(value: Any) -> None:
    """Accept only an absolute path in its shortest spelling."""
    _require(isinstance(value, str) and value.startswith("/") and not value.startswith("//")
             and value != "/" and os.path.normpath(value) == value
             and not any(unicodedata.category(char) in ("Cc", "Cs") for char in value))


@contextmanager
def _open_directory(path: str, reason: str, parent: int | None = None) -> Iterator[int]:
    """Open a real directory. A link, another file type or an absent path is rejected."""
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
                             dir_fd=parent)
    except ValueError:
        raise Stop(reason) from None
    except OSError as error:
        raise Stop(reason if error.errno in _ABSENT else "input_unavailable") from None
    try:
        yield descriptor
    finally:
        os.close(descriptor)


def _is_protected(info: os.stat_result) -> bool:
    return info.st_uid == os.geteuid() and not info.st_mode & 0o022


# Binding

class Binding(NamedTuple):
    document: Json
    digest: str


def _load_binding(path: str, is_unread: PathCheck) -> Binding:
    data = _read_private(path, is_unread, "binding_rejected")
    with _rejecting("binding_rejected"):
        document = _parse(data)
        _validate_binding(document)
    return Binding(document, hashlib.sha256(data).hexdigest())


def _envelope(binding: Json, evidence: Json) -> Json:
    return {"schema_version": 1, "kind": "delivery",
            **{field: binding[field] for field in _KEY_FIELDS}, **evidence}


def _validate_binding(binding: Any) -> None:
    contract._fields(binding, _BINDING_FIELDS)
    contract._version(binding["schema_version"])
    contract._choice(binding["kind"], frozenset({"delivery_binding"}))
    for field in ("spec", "mode", "closure_reference"):
        contract._identifier(binding[field])
    delivery._validate_revision(binding["workflow_revision"])
    _require_path(binding["project_root"])
    delivery.validate_delivery(_envelope(binding, {field: [] for field in _EXPENSE_LISTS}))

    runs = delivery._records(binding["runs"])
    for run in runs:
        contract._fields(run, {"project", "run_id"})
        _require_path(run["project"])
        _require(isinstance(run["run_id"], str) and bool(_RUN_ID.match(run["run_id"])))
    # An attempt names only its run ID, so one ID may not stand for runs of two projects.
    _require(bool(delivery._unique((run["run_id"] for run in runs), "repeated run")))

    parts = delivery._records(binding["evidence"])
    for part in parts:
        contract._fields(part, {"path", "sha256"})
        _require_path(part["path"])
        contract._hash(part["sha256"])
    _require(0 < len(delivery._unique((part["path"] for part in parts), "repeated part"))
             <= MAX_EVIDENCE_PARTS)

    contract._fields(binding["report"], {"revision", "predecessor_sha256"})
    delivery._validate_positive(binding["report"]["revision"])
    if binding["report"]["revision"] == 1:
        _require(binding["report"]["predecessor_sha256"] is None)
    else:
        contract._hash(binding["report"]["predecessor_sha256"])


# Authority

def _load_authority(arguments: argparse.Namespace, binding: Binding,
                    is_unread: PathCheck) -> Json:
    """Return the signed fields after the signature of a registered key was verified."""
    data = _read_private(arguments.authority, is_unread, "authority_rejected")
    with _failing("input_unavailable"), _rejecting("authority_rejected"):
        authority = _parse(data)
        _validate_authority(authority, binding)
        _require(arguments.operation in authority["operations"])
        signature = bytes.fromhex(authority.pop("signature"))
        key = ingest.trusted_authority_key(arguments.authority_key)
        message = AUTHORITY_DOMAIN + contract.canonical_bytes(authority)
        _require(ingest.verify_rsa_sha256(key, message, signature))
    return authority


def _validate_authority(authority: Any, binding: Binding) -> None:
    contract._fields(authority, _AUTHORITY_FIELDS)
    contract._version(authority["schema_version"])
    contract._choice(authority["kind"], frozenset({"delivery_authority"}))
    for operation in delivery._records(authority["operations"]):
        contract._choice(operation, frozenset(_OPERATIONS))
    delivery._unique(authority["operations"], "repeated operation")
    _require(authority["binding_sha256"] == binding.digest
             and authority["project_id"] == binding.document["project_id"]
             and authority["evidence_sha256"] == [
                 part["sha256"] for part in binding.document["evidence"]])
    contract._fields(authority["store"], {"scope", "path"})
    contract._choice(authority["store"]["scope"], frozenset({"full", "isolated"}))
    _require_path(authority["store"]["path"])
    for item in delivery._records(authority["attestations"]):
        contract._fields(item, {"record_sha256", "workers", "covers_until"})
        contract._hash(item["record_sha256"])
        for worker in delivery._records(item["workers"]):
            contract._identifier(worker)
        if item["covers_until"] is not None:
            contract._timestamp(item["covers_until"])
    delivery._unique((item["record_sha256"] for item in authority["attestations"]),
                     "repeated attestation")
    _require(isinstance(authority["signature"], str)
             and bool(_SIGNATURE.match(authority["signature"])))


# Evidence

def _load_evidence(binding: Json, is_unread: PathCheck) -> Json:
    """Return the delivery envelope of the frozen evidence that the binding lists."""
    lists: dict[str, list[Any]] = {}
    for part in binding["evidence"]:
        data = _read_private(part["path"], is_unread, "evidence_rejected")
        with _rejecting("evidence_rejected"):
            _require(hashlib.sha256(data).hexdigest() == part["sha256"])
            value = _parse(data)
            contract._fields(value, {"schema_version", "kind"}, set(_EVIDENCE_LISTS))
            contract._version(value["schema_version"])
            contract._choice(value["kind"], frozenset({"delivery_evidence"}))
            for field in value.keys() & set(_EVIDENCE_LISTS):
                lists.setdefault(field, []).extend(delivery._records(value[field]))
    with _rejecting("evidence_rejected"):
        envelope = delivery.validate_delivery(_envelope(binding, lists))
        run_ids = {run["run_id"] for run in binding["runs"]}
        _require(all(item["run_id"] in run_ids for item in envelope["observed_attempts"]))
    return envelope


class Attestations(NamedTuple):
    """What the signed authority says about every decision and coverage claim.

    The workers are named for a result, or under None for the delivery as a whole.
    """
    reach: dict[str, str | None]
    workers: dict[str | None, set[str]]
    started: set[str]


def _judged_records(envelope: Json) -> list[Json]:
    return [*envelope.get("quality_revisions", []), *envelope.get("coverage_evidence", [])]


def _person(identifier: str) -> str:
    """Ignore differences in case and spelling that could hide a self review."""
    return unicodedata.normalize("NFKC", identifier).casefold()


def _is_independent(record: Json, attestations: Attestations) -> bool:
    """Tell whether the signed names prove that the author did none of the judged work.

    A missing name proves nothing, because nobody is ruled out by an empty list.
    """
    author = _person(record["authority"] if "subject" in record else record["reviewer"])
    workers, result_id = attestations.workers, record.get("result_id")
    placed = set().union(*(names for key, names in workers.items() if key is not None))
    if result_id is None:
        is_unnamed = not workers[None] and any(
            not workers.get(started) for started in attestations.started)
        return not is_unnamed and author not in placed | workers[None]
    if not workers.get(result_id):
        return (record.get("decision") != "accepted" and result_id not in attestations.started
                and author not in placed | workers[None])
    # Whoever is named only for the delivery as a whole may have worked on any result.
    return author not in workers[result_id] and author not in workers[None] - placed


def _attest(envelope: Json, authority: Json) -> Attestations:
    """Require one attestation for every record and stop where ignoring one would mislead.

    Ignoring a withdrawal that is unproven, late or not independent would silently restore an
    older acceptance, so such a record ends the command instead of being skipped.
    """
    signed = {item["record_sha256"]: item for item in authority["attestations"]}
    records = {contract.content_id(record): record for record in _judged_records(envelope)}
    if records.keys() - signed.keys():
        raise Stop("evidence_unattested")
    # All workers of a result count for each of its records, whichever attestation names them.
    workers: dict[str | None, set[str]] = {None: set()}
    for digest, record in records.items():
        people = {_person(worker) for worker in signed[digest]["workers"]}
        workers.setdefault(record.get("result_id"), set()).update(people)
    found = Attestations({digest: item["covers_until"] for digest, item in signed.items()},
                         workers, {item["result_id"] for item in envelope["observed_attempts"]})
    with _rejecting("evidence_rejected"):
        _require(not signed.keys() - records.keys())
        end = contract._instant(envelope["observation_end"])
        for record in records.values():
            _require(contract._instant(record["observed_at"]) <= end)
            _require(record.get("decision", "accepted") == "accepted"
                     or _is_independent(record, found))
    return found


# Store

def _check_store(requested: str, store: Json, shared: list[str]) -> None:
    """Require the exact authorized store. Partial authority never covers a shared one."""
    path = store["path"]
    if requested != path:
        raise Stop("store_rejected")
    with _failing("input_unavailable"), _open_directory(path, "store_rejected") as directory:
        with _rejecting("store_rejected"):
            _require(directory_path(directory) == path)
            if store["scope"] == "full":
                return
            _require(not _is_in_store(path, shared)
                     and not any(_is_inside(place, [path]) for root in shared
                                 for place in (root, _runs(root))))
            _require(_is_protected(os.fstat(directory)))
        with _open_directory("runs", "store_rejected", directory) as runs:
            with _rejecting("store_rejected"):
                _require(_is_protected(os.fstat(runs)))
                for name in os.listdir(runs):
                    info = os.stat(name, dir_fd=runs, follow_symlinks=False)
                    _require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                             and _is_protected(info)
                             and (info.st_dev, info.st_ino) not in _identities(
                                 _runs(root, name) for root in shared))


class Grant(NamedTuple):
    """Everything that one complete verification established."""
    binding: Binding
    authority: Json
    envelope: Json
    attestations: Attestations
    stores: list[str]


def _authorize(arguments: argparse.Namespace) -> Grant:
    """Verify in the order of trust: binding, authority, evidence, store."""
    shared = _shared_stores()
    stores = [*shared, arguments.store]

    def is_unread(path: str) -> bool:
        # Only the runs of the requested store are off limits, because it is not verified yet.
        return (_is_in_store(path, shared) or _is_inside(path, [_runs(arguments.store)])
                or _may_be_run(path, stores))

    binding = _load_binding(arguments.delivery, is_unread)
    if arguments.project != binding.document["project_root"]:
        raise Stop("project_rejected")
    authority = _load_authority(arguments, binding, is_unread)
    envelope = _load_evidence(binding.document, is_unread)
    attestations = _attest(envelope, authority)
    _check_store(arguments.store, authority["store"], shared)
    return Grant(binding, authority, envelope, attestations, stores)


# Dataset

class Runs(NamedTuple):
    """The verified selection of the loader."""
    selected: list[str]
    missing: list[str]
    latest: dict[str, str]
    lint: Json


def _read_dataset(stream: BinaryIO) -> bytes:
    chunks, size = [], 0
    with _failing("input_unavailable"):
        while chunk := stream.read(min(65536, DATASET_LIMIT + 1 - size)):
            chunks.append(chunk)
            size += len(chunk)
            if size > DATASET_LIMIT:
                raise Stop("dataset_rejected")
    return b"".join(chunks)


def _load_runs(data: bytes, grant: Grant) -> Runs:
    with _rejecting("dataset_rejected"):
        # The loader reports rates, so its numbers may have fractions, unlike signed inputs.
        dataset = json.loads(data, object_pairs_hook=sources._unique_pairs,
                             parse_constant=sources._invalid_constant)
        sources._bounded_raw_tree(dataset)
        _require(isinstance(dataset, dict))
        _require({"status", "files", "delivery_runs", "affected_runs", "usable_records"}
                 <= dataset.keys())
        contract._choice(dataset["status"], frozenset({"ok", "partial", "unavailable"}))
        contract.validate_counter(dataset["affected_runs"])
        by_file = _selected_runs(dataset, grant)
        records = delivery._records(dataset["usable_records"])
        _require(dataset["status"] == "ok" or not records)
        latest, closed = _run_records(records, by_file, grant.envelope["cutoff"])
    selected = sorted(run["run_id"] for run in by_file.values())
    missing = sorted({run["run_id"] for run in grant.binding.document["runs"]} - set(selected))
    attempted = {item["run_id"] for item in grant.envelope["observed_attempts"]}
    unattributed = {run["run_id"] for run in grant.binding.document["runs"]} - attempted
    reasons = {"lint_unavailable": dataset["status"] == "unavailable",
               "records_excluded": bool(dataset["affected_runs"]), "run_missing": bool(missing),
               "run_unattributed": bool(unattributed), "run_open": bool(set(selected) - closed)}
    if dataset["status"] == "partial":
        lint = {"value": "unstable", "reason": None}
    else:
        reason = next((name for name, applies in reasons.items() if applies), None)
        lint = {"value": None if reason else "stable", "reason": reason}
    return Runs(selected, missing, latest, lint)


def _selected_runs(dataset: Json, grant: Grant) -> dict[str, Json]:
    """Map every selected file to its run after proving that the run is authorized."""
    authorized = {(run["project"], run["run_id"]) for run in grant.binding.document["runs"]}
    directory = f"{grant.authority['store']['path']}/runs"
    runs = delivery._records(dataset["delivery_runs"])
    for run in runs:
        contract._fields(run, {"file", "project", "run_id"})
        _require(all(isinstance(value, str) for value in run.values()))
        _require((run["project"], run["run_id"]) in authorized)
        _require(os.path.dirname(run["file"]) == directory and run["file"].endswith(".jsonl"))
    delivery._unique((run["run_id"] for run in runs), "repeated run")
    delivery._unique((run["file"] for run in runs), "repeated file")
    files = delivery._records(dataset["files"])
    _require(all(isinstance(name, str) for name in files)
             and sorted(files) == sorted(run["file"] for run in runs))
    return {run["file"]: run for run in runs}


def _run_records(rows: list[Any], by_file: dict[str, Json],
                 cutoff: str) -> tuple[dict[str, str], set[str]]:
    """Return the time of the latest record and the closed runs, both up to the cutoff."""
    latest: dict[str, str] = {}
    closed: set[str] = set()
    for row in rows:
        contract._fields(row, {"file", "line", "record"})
        _require(isinstance(row["file"], str) and row["file"] in by_file
                 and isinstance(row["record"], dict))
        run, record = by_file[row["file"]], row["record"]
        _require(record.get("run_id") == run["run_id"])
        _require(record.get("event") != "run-start" or record.get("project") == run["project"])
        contract._timestamp(record.get("ts"))
        if contract._instant(record["ts"]) > contract._instant(cutoff):
            continue  # Whatever happened later, the run was still open at the cutoff.
        if record.get("event") == "run-end":
            closed.add(run["run_id"])
        latest[run["run_id"]] = max(latest.get(run["run_id"], record["ts"]), record["ts"],
                                    key=contract._instant)
    return latest, closed


# Report

def _facts(claim: Json, envelope: Json, runs: Runs) -> list[str]:
    """List the times of the facts that a claim covers and must not be older than."""
    result_id = claim.get("result_id")
    covered = {item["run_id"] for item in envelope["observed_attempts"]
               if result_id in (None, item["result_id"])}
    times = [at for run_id, at in runs.latest.items() if result_id is None or run_id in covered]
    if claim["subject"] == "follow_up":
        times += [item["observed_at"] for item in envelope.get("quality_revisions", [])
                  if result_id in (None, item["result_id"])
                  and contract._instant(item["observed_at"])
                  <= contract._instant(envelope["cutoff"])]
    return times


def _verify_claims(grant: Grant, runs: Runs) -> Verifier:
    """Judge claims by the signed attestations. Every record is known to have one."""
    envelope, attestations = grant.envelope, grant.attestations
    cutoff = contract._instant(envelope["cutoff"])

    def verify_claim(claim: Json) -> bool:
        if claim["state"] != "complete":
            return True  # A stated gap counts, whoever reports it and however old it is.
        reach = attestations.reach[contract.content_id(claim)]
        observed = contract._instant(claim["observed_at"])
        # No claim can reach beyond the end of the observation that it rests on.
        if claim["subject"] == "no_work" and attestations.workers.get(claim["result_id"]):
            return False  # The signed list of workers contradicts the proof of no work.
        return (_is_independent(claim, attestations) and reach is not None
                and contract._instant(reach) >= cutoff
                and contract._instant(envelope["observation_end"]) >= cutoff
                and all(contract._instant(at) <= observed for at in _facts(claim, envelope, runs)))

    return verify_claim


def _build_document(grant: Grant, runs: Runs) -> Json:
    binding, link = grant.binding, grant.binding.document["report"]
    with _rejecting("evidence_rejected"):
        report = delivery.validate_report(delivery.build_report(
            {**grant.envelope, "lint_snapshot": runs.lint},
            lambda revision: _is_independent(revision, grant.attestations),
            _verify_claims(grant, runs)))
    authority_digest = contract.content_id(grant.authority)
    return {"schema_version": 1, "kind": "delivery_report_revision",
            "revision": link["revision"], "predecessor_sha256": link["predecessor_sha256"],
            "binding_sha256": binding.digest, "authority_sha256": authority_digest,
            "input_sha256": contract.content_id({
                "binding_sha256": binding.digest, "authority_sha256": authority_digest,
                "runs": runs._asdict()}),
            "runs": {"selected_count": len(runs.selected), "missing_run_ids": runs.missing},
            "report": report}


def _summary(document: Json, digest: str) -> str:
    """Describe the report without any identifier, path or provider scope."""
    report = document["report"]
    lines = [f"Delivery report, revision {document['revision']}", f"Report digest: {digest}",
             f"Predecessor digest: {document['predecessor_sha256'] or 'none'}",
             f"Input digest: {document['input_sha256']}", f"Status: {report['status']}",
             f"Comparable: {'yes' if report['comparable'] else 'no'}",
             f"Assigned results: {report['populations']['assigned']['count']}",
             f"Accepted results: {report['populations']['accepted']['count']}",
             f"Missing runs: {len(document['runs']['missing_run_ids'])}"]
    for row in report["prices"]:
        price = row["price"] or f"withheld ({', '.join(row['reasons'])})"
        lines.append(f"{row['basis']} {row['unit']}: known {row['known_amount'] or 'nothing'}, "
                     f"price per accepted result {price}")
    lines += [f"Gap: {gap['kind']}" + (f" ({len(gap['ids'])})" if gap["ids"] else "")
              for gap in report["gaps"]]
    return "\n".join(lines) + "\n"


# Publication

def _check_reports(directory: int, path: str, stores: list[str]) -> None:
    """Require a private directory that is still at its place outside every store."""
    with _failing("input_unavailable"), _rejecting("reports_rejected"):
        info = os.fstat(directory)
        _require(info.st_uid == os.geteuid() and stat.S_IMODE(info.st_mode) == 0o700
                 and directory_path(directory) == path and not _is_in_store(path, stores))


def _read_saved(directory: int, name: str, limit: int) -> bytes | None:
    """Return a saved file, None if it is absent, or raise ValueError if it was replaced."""
    try:
        descriptor = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC,
                             dir_fd=directory)
    except FileNotFoundError:
        return None
    except OSError as error:
        _require(error.errno != errno.ELOOP)
        raise
    with os.fdopen(descriptor, "rb") as stream:
        info = os.fstat(descriptor)
        _require(stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid()
                 and stat.S_IMODE(info.st_mode) == 0o600 and info.st_nlink == 1
                 and info.st_size <= limit)
        return stream.read(limit + 1)


def _report_name(binding: Json, revision: int) -> str:
    """Name a revision without revealing its project or task."""
    key = contract.content_id({field: binding[field] for field in ("project_id", "task_id")})
    return f"{key}.r{revision}"


class Link(NamedTuple):
    """What a revision states about the one before it and the limits that it sets."""
    revision: int
    predecessor: str | None
    generation: int
    cutoff: str


class History(NamedTuple):
    """The new evidence, against which every published decision is compared."""
    generation: int
    results: set[str]
    records: dict[tuple[str, str], list[Json]]
    decided: dict[tuple[str, str], Json]


def _history(grant: Grant) -> History:
    envelope = grant.envelope
    records: dict[tuple[str, str], list[Json]] = {}
    distinct = {contract.content_id(item): item for item in envelope.get("quality_revisions", [])}
    for item in distinct.values():
        records.setdefault(delivery._obligation_key(item), []).append(item)
    decisions = delivery.resolve_decisions(
        envelope, lambda revision: _is_independent(revision, grant.attestations))["decisions"]
    return History(envelope["generation"], {item["result_id"] for item in envelope["assignments"]},
                   records, {delivery._obligation_key(row): row for row in decisions})


def _check_ancestors(directory: int, grant: Grant) -> None:
    """Follow the links to the first revision and compare each report with the new evidence.

    The previous report alone is not enough: it says nothing about a result that it left out.
    """
    binding = grant.binding.document
    link = Link(binding["report"]["revision"], binding["report"]["predecessor_sha256"],
                binding["generation"], binding["cutoff"])
    if link.revision == 1:
        return
    with _failing("input_unavailable"), _rejecting("predecessor_rejected"):
        history = _history(grant)
        while link.revision > 1:
            link = _check_ancestor(directory, binding, link, history)
        _require(link.predecessor is None)


def _check_ancestor(directory: int, binding: Json, link: Link, history: History) -> Link:
    """Require one linked revision unchanged, for the same task and not from the future."""
    data = _read_saved(directory, f"{_report_name(binding, link.revision - 1)}.json", REPORT_LIMIT)
    _require(data is not None and hashlib.sha256(data).hexdigest() == link.predecessor)
    document = _parse(data)
    contract._fields(document, _DOCUMENT_FIELDS)
    contract._version(document["schema_version"])
    contract._choice(document["kind"], frozenset({"delivery_report_revision"}))
    _require(document["revision"] == link.revision - 1)
    report = delivery.validate_report(document["report"])
    _require(all(report[field] == binding[field] for field in ("project_id", "task_id"))
             and report["generation"] <= link.generation
             and contract._instant(report["cutoff"]) <= contract._instant(link.cutoff))
    _require_kept_decisions(report, history)
    return Link(document["revision"], document["predecessor_sha256"], report["generation"],
                report["cutoff"])


def _require_kept_decisions(report: Json, history: History) -> None:
    """Require every published decision in the new evidence, so none is lost silently."""
    published = {delivery._obligation_key(row): row for row in report["decisions"]}
    if report["generation"] == history.generation:
        _require(published.keys() <= history.decided.keys())
    for key, row in published.items():
        if row["result_id"] in history.results and row["evidence"]:
            _require(_is_kept(row, report, history.records.get(key, []),
                              history.decided.get(key, {})))


def _is_kept(row: Json, report: Json, records: list[Json], decided: Json) -> bool:
    """Tell whether the new records contain a published decision that still has its effect."""
    cutoff = contract._instant(report["cutoff"])
    sources: dict[int, list[Json]] = {}
    for item in records:
        if (item["evidence_digest"] in row["evidence"]
                and contract._instant(item["observed_at"]) <= cutoff
                and (item["decision"] not in ("accepted", "rejected")
                     or item["delivery_revision"] == report["delivery_revision"])):
            sources.setdefault(item["sequence"], []).append(item)
    # Whatever replaces an acceptance hides no withdrawal, so it may also be found late.
    return any(_explains(row, items) and (
        row["state"] == "accepted" or _has_effect(row, sequence, cutoff, decided))
               for sequence, items in sources.items())


def _explains(row: Json, items: list[Json]) -> bool:
    """Tell whether records of one sequence lead to the published state."""
    if row["reason"] == "decision_conflict":
        return len(items) > 1 and {item["evidence_digest"] for item in items} == {*row["evidence"]}
    return any(delivery._DECISION_STATES[item["decision"]] == (row["state"], row["reason"])
               for item in items)


def _has_effect(row: Json, sequence: int, cutoff: Any, decided: Json) -> bool:
    """Let only a later decision settle what was published as withdrawn, open or rejected.

    The published report has no sequences. A decision that is older than its cutoff but now
    outranks it was either withheld from that report or renumbered since.
    """
    if decided["reason"] is not None or decided["state"] == row["state"]:
        return True
    latest = decided["revisions"][0]
    return latest["sequence"] > sequence and contract._instant(latest["observed_at"]) > cutoff


def _is_saved(directory: int, name: str, data: bytes) -> bool:
    """Tell whether exactly these bytes are saved. Anything else under the name is a conflict."""
    with _failing("publication_failed"), _rejecting("revision_conflict"):
        saved = _read_saved(directory, name, len(data))
        _require(saved is None or saved == data)
    return saved is not None


def _install_new(directory: int, name: str, data: bytes, check_place: Callable[[], None]) -> None:
    descriptor = open_publication_file(directory, "report")
    try:
        os.fchmod(descriptor, 0o600)
        remaining = memoryview(data)
        while remaining:
            remaining = remaining[os.write(descriptor, remaining):]
        os.fsync(descriptor)
        check_place()
        install_publication_file(descriptor, directory, name)
    finally:
        os.close(descriptor)


def _install(directory: int, name: str, data: bytes, check_place: Callable[[], None]) -> bool:
    """Save a file once. Return False when equal bytes are already saved under its name."""
    is_new = False
    with _failing("publication_failed"):
        if not _is_saved(directory, name, data):
            try:
                _install_new(directory, name, data, check_place)
                is_new = True
            except FileExistsError:
                if not _is_saved(directory, name, data):
                    raise
        # An earlier writer may have stopped before its directory entry was durable.
        os.fsync(directory)
    return is_new


def _install_revision(directory: int, name: str, report: bytes, summary: bytes,
                      check_place: Callable[[], None]) -> bool:
    """Save the report, which is the commit point, and then its summary."""
    _is_saved(directory, f"{name}.txt", summary)
    is_new = _install(directory, f"{name}.json", report, check_place)
    try:
        _install(directory, f"{name}.txt", summary, check_place)
    except Stop:
        if is_new:  # The report is saved, so this is no rejection. A retry adds the summary.
            raise Stop("publication_failed") from None
        raise
    return is_new


def _publish(arguments: argparse.Namespace, stdin: BinaryIO) -> Json:
    grant = _authorize(arguments)
    with _open_directory(arguments.reports, "reports_rejected") as directory:
        def check_place() -> None:
            _check_reports(directory, arguments.reports, grant.stores)

        check_place()
        data = _read_dataset(stdin)
        # The dataset can arrive much later, so nothing verified before it is still trusted.
        grant = _authorize(arguments)
        document = _build_document(grant, _load_runs(data, grant))
        encoded = contract.canonical_bytes(document) + b"\n"
        if len(encoded) > REPORT_LIMIT:
            raise Stop("evidence_rejected")
        digest = hashlib.sha256(encoded).hexdigest()
        name = _report_name(grant.binding.document, document["revision"])
        _check_ancestors(directory, grant)
        is_new = _install_revision(directory, name, encoded,
                                   _summary(document, digest).encode("utf-8"), check_place)
    return {"schema_version": 1, "kind": "delivery_publication",
            "status": "published" if is_new else "existing", "revision": document["revision"],
            "report_sha256": digest, "report_status": document["report"]["status"],
            "report_file": f"{name}.json", "summary_file": f"{name}.txt"}


# Command line

def _select(arguments: argparse.Namespace) -> Json:
    grant = _authorize(arguments)
    return {"schema_version": 1, "kind": "delivery_selection", "status": "authorized",
            "binding_sha256": grant.binding.digest, "store": grant.authority["store"],
            "runs": sorted(grant.binding.document["runs"],
                           key=lambda run: (run["project"], run["run_id"]))}


def _run(arguments: list[str], stdin: BinaryIO) -> Json:
    options = _parse_arguments(arguments)
    return _publish(options, stdin) if options.operation == "publish" else _select(options)


def _write(stream: BinaryIO, answer: Json) -> None:
    remaining = memoryview(json.dumps(answer, sort_keys=True).encode("ascii") + b"\n")
    while remaining:
        written = stream.write(remaining)
        if not written:
            raise OSError("output failed")
        remaining = remaining[written:]
    stream.flush()


def main(arguments: list[str], stdin: BinaryIO, stdout: BinaryIO, stderr: TextIO) -> int:
    """Run one operation, answer on stdout and return the exit code."""
    reason = None
    try:
        answer = _run(arguments, stdin)
    except Stop as stop:
        reason = stop.reason
        answer = {"schema_version": 1, "kind": "delivery_refusal", "status": "invalid",
                  "reason": reason}
    except Exception:  # Nobody can tell what happened, and the text could be private.
        reason = "unexpected_failure"
    if reason is None or EXIT_CODES[reason] == 2:
        try:
            _write(stdout, answer)
        except Exception:
            reason = "output_failed"
    if reason is None:
        return 0
    try:
        stderr.write(f"delivery report: {reason}\n")
        stderr.flush()
    except Exception:
        pass  # The exit code still tells the caller what happened.
    return EXIT_CODES[reason]


def _main() -> int:
    if None in (sys.stdin, sys.stdout, sys.stderr):
        return 3  # A file opened later would take the place of the closed stream.
    # Without a buffer nothing is left to fail while the interpreter shuts down.
    with (open(sys.stdin.fileno(), "rb", buffering=0, closefd=False) as stdin,
          open(sys.stdout.fileno(), "wb", buffering=0, closefd=False) as stdout):
        return main(sys.argv[1:], stdin, stdout, sys.stderr)


if __name__ == "__main__":
    try:
        sys.exit(_main())
    except KeyboardInterrupt:
        # A traceback could show private paths of the operation that was interrupted.
        raise SystemExit(130) from None
