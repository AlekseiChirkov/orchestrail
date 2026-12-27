"""Bulk selection under the live delivery-session writer lease.

All actions take a root-relative task and provider. selection-write also takes
decisions keyed by leaf ID (select_route results). selection-recover finishes
a pending pair. selection-read is read-only and requires the same exclusion.
The result is a scoped checkpoint, never execution permission. Errors return
ok=false with an error string through the session.
"""
from __future__ import annotations

from datetime import date, datetime, timezone
from uuid import uuid4
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import tempfile
from typing import Any

from delivery_locks import LockRefused
from delivery_state import Blocked, SessionLease, WriterLease, refuse_credentials
from finalization_support import Refusal, safe_path
import model_plan as plan

# JSON values carry distinct named and inherited decision shapes.
Record = dict[str, Any]
ACTIONS = {"selection-write", "selection-read", "selection-recover"}
SCOPE = ("ID", "Name", "Key Steps (summary)", "Depends On")
FIELDS = {"status", "kind", "provider", "confidence", "model", "effort", "evidence", "unknowns", "reasons"}
OBSERVATION = {"route_observation", "observation_date", "observed_default"}


def unique(pairs: list[tuple[str, Any]]) -> Record:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON fields")
    return result


def _json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _digest(text: str) -> str:
    return sha256(text.encode()).hexdigest()


def _choice(value: Record, provider: str) -> str:
    if not isinstance(value, dict) or value.get("provider") != provider or value.get("status") != "selected":
        raise ValueError("expected a selected route for the active provider")
    kind = value.get("kind")
    inherited = kind == "session-default"
    plan._object(value, FIELDS | (OBSERVATION if inherited else set()), "decision")
    for key in ("evidence", "unknowns", "reasons"):
        if not isinstance(value[key], list) or (key == "evidence" and not value[key]):
            raise ValueError("missing decision evidence")
        for item in value[key]:
            plan._text(item, key)
    if value["confidence"] != ("verified" if kind == "verified-model" else "preliminary"):
        raise ValueError("inconsistent selection confidence")
    if inherited:
        observed = value["observation_date"]
        if (value["model"] is not None or value["effort"] is not None
                or date.fromisoformat(observed).isoformat() != observed
                or plan._text(value["route_observation"], "route") not in value["evidence"]):
            raise ValueError("invalid inherited route observation")
        plan._identity(value["observed_default"], provider)
        return plan.DEFAULT_CELL
    model = plan._identity(value["model"], provider)
    if kind not in ("verified-model", "configured-fallback") or model is None:
        raise ValueError("expected a named route")
    plan._text(value["effort"], "effort")
    return model["id"]


def _scope(directory: Path, document: str) -> dict[str, dict[str, str]]:
    table = plan._parse(document)
    descriptions: dict[str, Path] = {}
    for child in directory.iterdir():
        match = re.fullmatch(r"(T-[0-9]+[a-z]*)(?:-.+)?", child.name)
        if match:
            path = safe_path(child / "description.md", directory)
            if match[1] in descriptions or not path.is_file():
                raise ValueError("missing or ambiguous leaf description")
            descriptions[match[1]] = path
    scope = {}
    for cells in table.rows:
        row = dict(zip(table.columns, cells))
        key = row["ID"]
        raw = descriptions.pop(key).read_bytes()
        declared = row.get("Type")
        types = re.findall(r"(?m)^- type: (leaf|composite)[ \t]*\r?$", raw.decode())
        if (len(types) > 1 or declared not in (None, "leaf", "composite")
                or (types and declared and types[0] != declared)):
            raise ValueError("ambiguous plan or description type")
        if (declared or (types and types[0])) == "composite":
            continue
        data = json.dumps([row[name] for name in SCOPE], ensure_ascii=False, separators=(",", ":"))
        scope[key] = {"description_sha256": sha256(raw).hexdigest(), "row_sha256": _digest(data)}
    if descriptions or not scope:
        raise ValueError("plan does not cover the current descriptions")
    return scope


def _state(text: str, provider: str, checkpoint: Record | None = None) -> str:
    """Keep each provider on one line. Never reserialize another provider or legacy notes."""
    lines = text.splitlines(keepends=True)
    visible = plan._visible(lines)
    headings = [i for i, line in visible if line.strip() == "## Model Selection"]
    prefix = "selection-" + provider + ": "
    indices = [i for i, line in visible if line.lstrip().startswith(prefix.rstrip())]
    if len(headings) > 1 or len(indices) > 1:
        raise ValueError("ambiguous model selection section")
    newline = "\r\n" if "\r\n" in text else "\n"
    if indices:
        index = indices[0]
        if (not headings or index <= headings[0] or not lines[index].startswith(prefix)
                or any(headings[0] < i < index and re.match(r"^ {0,3}#{1,2}\s", line) for i, line in visible)):
            raise ValueError("misplaced selection checkpoint")
        current = lines[index].rstrip("\r\n")
        if checkpoint is None:
            return current[len(prefix):]
        lines[index] = prefix + _json(checkpoint) + lines[index][len(current):]
        return "".join(lines)
    if checkpoint is None:
        raise ValueError("missing provider checkpoint")
    entry = prefix + _json(checkpoint)
    if not headings:
        return text + newline + "## Model Selection" + newline + entry + newline
    index = headings[0]
    if not lines[index].endswith("\n"):
        return text + newline + entry
    lines.insert(index + 1, entry + newline)
    return "".join(lines)


def _render(directory: Path, provider: str, before: list[str], decisions: Record) -> tuple[list[str], Record]:
    document, state = before
    scope = _scope(directory, document)
    plan._object(decisions, set(scope), "bulk decisions")
    refuse_credentials(decisions)
    choices = {key: _choice(value, provider) for key, value in decisions.items()}
    records = {key: dict(value, **scope[key]) for key, value in decisions.items()}
    result = {"selection": "complete", "provider": provider, "decisions": records}
    updated = [plan.select_column(document, provider, choices), _state(state, provider, result)]
    if _state(updated[1], provider) != _json(result):
        raise ValueError("unreadable selection checkpoint")
    return updated, result


def _files(root: Path, lease: WriterLease, task: str, provider: str) -> tuple[Path, list[Path]]:
    plan._provider(provider)
    if lease.descriptor is None or not re.fullmatch(r"\.ai/tasks/todo/[^/]+", task):
        raise ValueError("selection requires an active lease and a todo task")
    directory = safe_path(root / task, root)
    if directory.parent != root / ".ai/tasks/todo" or directory.relative_to(root).as_posix() != task:
        raise ValueError("invalid task path")
    paths = [safe_path(directory / name, root) for name in ("plan.md", "state.md")]
    if any(not path.is_file() or path.stat().st_nlink != 1 for path in paths):
        raise ValueError("selection requires independent regular files")
    journal = safe_path(lease.directory / ("selection-" + _digest(str(directory)) + ".intent"))
    return journal, paths


def read_checkpoint(root: Path, lease: WriterLease, task: str, provider: str) -> Record:
    """Validate every leaf, the active cells and scope hashes without modifying either file."""
    journal, paths = _files(root, lease, task, provider)
    if journal.exists():
        raise ValueError("pending selection requires recovery")
    before = [path.read_bytes().decode() for path in paths]
    saved = json.loads(_state(before[1], provider), object_pairs_hook=unique)
    if not isinstance(saved, dict) or not isinstance(saved.get("decisions"), dict):
        raise ValueError("invalid selection checkpoint")
    decisions = {}
    for key, entry in saved["decisions"].items():
        if not isinstance(entry, dict):
            raise ValueError("invalid decision entry")
        item = dict(entry)
        item.pop("description_sha256")
        item.pop("row_sha256")
        decisions[key] = item
    updated, result = _render(paths[0].parent, provider, before, decisions)
    if updated != before:
        raise ValueError("stale or inconsistent selection checkpoint")
    return result


def _sync(directory: Path) -> None:
    descriptor = os.open(directory, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _replace(path: Path, data: str) -> None:
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            if path.exists():
                os.fchmod(stream.fileno(), path.stat().st_mode & 0o777)
            stream.write(data.encode())
            stream.flush()
            os.fsync(stream.fileno())
            os.replace(temporary, path)
            _sync(path.parent)
        finally:
            temporary.unlink(missing_ok=True)


def _publish(root: Path, lease: WriterLease, task: str, provider: str, request: Record) -> Record:
    journal, paths = _files(root, lease, task, provider)
    current = [path.read_bytes().decode() for path in paths]
    recovering = request["action"] == "selection-recover"
    if recovering:
        raw = journal.read_bytes()
        saved = json.loads(raw, object_pairs_hook=unique)
        before, decisions = saved["before"], saved["decisions"]
        if not isinstance(before, list) or len(before) != 2 or not all(isinstance(text, str) for text in before):
            raise ValueError("invalid selection intent")
    else:
        if journal.exists():
            raise ValueError("pending selection requires recovery")
        before, decisions = current, request["decisions"]
    after, result = _render(paths[0].parent, provider, before, decisions)
    intent = _json(dict(paths=list(map(str, paths)), provider=provider, decisions=decisions,
                        before=before, after=after, before_sha256=list(map(_digest, before)),
                        after_sha256=list(map(_digest, after))))
    # Regenerate the complete intended transformation before trusting any journal bytes.
    if recovering:
        if raw != intent.encode():
            raise ValueError("selection intent does not match scope, provider or content")
    else:
        _replace(journal, intent)
    if any(value not in (old, new) for value, old, new in zip(current, before, after)):
        raise ValueError("selection recovery blocked by divergent files")
    for path, old, new in zip(paths, before, after):
        observed = path.read_bytes()
        if observed != new.encode():
            if observed != old.encode():
                raise ValueError("selection file changed during recovery")
            _replace(path, new)
    if any(sha256(path.read_bytes()).hexdigest() != _digest(new) for path, new in zip(paths, after)):
        raise ValueError("selection verification failed")
    if _render(paths[0].parent, provider, after, decisions) != (after, result):
        raise ValueError("selection scope changed during publication")
    journal.unlink()
    _sync(journal.parent)
    return result


def _actual(receipt: Record, entry: Record, today: date) -> Record | None:
    fields = {"execution_id", "date", "reference"}
    provider = entry["provider"]
    if "model" in receipt:
        plan._object(receipt, fields | {"model"}, "receipt")
        actual = plan._identity(receipt["model"], provider)
        if not actual or entry["expected"] not in (None, actual):
            raise ValueError("receipt identity mismatch")
    else:
        plan._object(receipt, fields | {"provider", "outcome"}, "receipt")
        if receipt["provider"] != provider or receipt["outcome"] not in ("completed", "failed"):
            raise ValueError("receipt outcome mismatch")
        actual = None
    plan._text(receipt["reference"], "receipt reference")
    if (receipt["execution_id"] != entry["execution_id"] or
            not date.fromisoformat(entry["date"]) <= date.fromisoformat(receipt["date"]) <= today or
            date.fromisoformat(receipt["date"]).isoformat() != receipt["date"]):
        raise ValueError("receipt does not match execution or date")
    return actual


def _stopped(reason: str) -> Record:
    return dict(status="stopped", dispatch=False, requested=None, resolved=None, actual=None,
                overrides={}, reasons=[reason])


def _save_dispatch(path: Path, entries: Record) -> None:
    _replace(path, _json(dict(entries=entries, sha256=_digest(_json(entries)))))


def _history(path: Path) -> Record:
    if not path.exists():
        return {}
    record = json.loads(path.read_bytes(), object_pairs_hook=unique)
    plan._object(record, {"entries", "sha256"}, "dispatch history")
    entries = record["entries"]
    if not isinstance(entries, dict) or record["sha256"] != _digest(_json(entries)):
        raise ValueError("invalid dispatch history")
    return entries


def _reconcile(path: Path, entries: Record, row: str, receipt: Record,
               today: date, report: Record) -> Record:
    entry = entries[row]
    try:
        actual = _actual(receipt, entry, today)
    except (ValueError, KeyError, TypeError):
        return _stopped("invalid execution receipt")
    if entry["receipt"] is None:
        refuse_credentials(receipt)
        entry["receipt"] = receipt
        _save_dispatch(path, entries)
    elif entry["receipt"] != receipt:
        return _stopped("conflicting execution receipt")
    return dict(report, dispatch=False, actual=actual, execution_id=entry["execution_id"],
                outcome=receipt.get("outcome", "observed"))


def _dispatch(root: Path, lease: SessionLease, request: Record) -> Record:
    """Reserve once per task leaf, even across provider changes and selection rewrites.

    Sessions of several worktrees share the ledger. Its lock covers the read, the
    decision and the replacement; a busy ledger stops the request without a change.

    Both actions take task, provider, row, validated catalog (or null) and current
    automatic selection inputs. Reconciliation adds a dated execution_id/reference
    receipt with either model identity or provider and terminal outcome.
    """
    reconcile = request["action"] == "selection-reconcile"
    fields = {"action", "task", "provider", "row", "catalog", "selection"}
    plan._object(request, fields | ({"receipt"} if reconcile else set()), "dispatch")
    journal, _ = _files(root, lease, request["task"], request["provider"])
    path = safe_path(lease.directory / ("dispatch-" + _digest(request["task"]) + ".ledger"))
    try:
        with lease.locks.ledger(path.name):
            return _decide(root, lease, request, journal, path)
    except LockRefused as error:
        return _stopped(f"dispatch ledger is busy: {error}")


def _decide(root: Path, lease: WriterLease, request: Record, journal: Path, path: Path) -> Record:
    """Answer one dispatch or reconciliation while the caller holds the ledger lock."""
    reconcile = request["action"] == "selection-reconcile"
    today = datetime.now(timezone.utc).date()
    task, provider, row = request["task"], request["provider"], request["row"]
    entries = _history(path)
    entry = entries.get(row)
    for key, previous in entries.items():
        if not isinstance(previous, dict) or "receipt" not in previous:
            raise ValueError("unknown dispatch outcome")
        if previous["receipt"] is None and (not reconcile or key != row):
            return _stopped("unknown prior dispatch outcome")
    # A terminal outcome certifies the old execution only. It grants no routing
    # authority and remains useful after a new selection or permission change.
    if reconcile and entry is not None and isinstance(request["receipt"], dict) and "outcome" in request["receipt"]:
        if entry["provider"] != provider:
            return _stopped("receipt provider mismatch")
        report = dict(status="reconciled", requested=None, resolved=None, overrides={}, reasons=[])
        return _reconcile(path, entries, row, request["receipt"], today, report)
    if journal.exists():
        return _stopped("pending selection requires recovery")
    checkpoint = read_checkpoint(root, lease, task, provider)
    decision = checkpoint["decisions"][row]
    scope = _digest(_json(decision))
    if entry is not None and (entry["provider"] != provider or entry["scope"] != scope):
        return _stopped("prior dispatch belongs to a different selection")
    report = plan.resolve_route(decision, request["catalog"], request["selection"], today)
    if report["status"] == "stopped":
        return dict(report, dispatch=False)
    if entry is None:
        if reconcile:
            return _stopped("receipt without dispatch")
        entry = dict(provider=provider, scope=scope, execution_id=uuid4().hex, date=today.isoformat(),
                     expected=decision["model"] or decision.get("observed_default"), receipt=None)
        entries[row] = entry
        _save_dispatch(path, entries)
        return dict(report, dispatch=True, execution_id=entry["execution_id"])
    receipt = request["receipt"] if reconcile else entry["receipt"]
    return _reconcile(path, entries, row, receipt, today, report)


def handle(root: Path, lease: SessionLease, request: Record) -> Record:
    try:
        action = request["action"]
        if action in ("selection-dispatch", "selection-reconcile"):
            try:
                return _dispatch(root, lease, request)
            except (OSError, ValueError, KeyError, TypeError, Refusal, RecursionError) as error:
                return _stopped(f"reselect: {error}")
        fields = {"action", "task", "provider"}
        if action not in ACTIONS or set(request) != (fields | {"decisions"} if action == "selection-write" else fields):
            raise ValueError("invalid selection request")
        if action == "selection-read":
            return read_checkpoint(root, lease, request["task"], request["provider"])
        return _publish(root, lease, request["task"], request["provider"], request)
    except (OSError, ValueError, KeyError, TypeError, Refusal, RecursionError) as error:
        raise Blocked(f"selection failed: {error}") from error
