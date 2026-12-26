"""Immutable finalization record: path, schema, atomic exclusive creation and identity rule.

A record copies the journal's persisted composite and retroactive binding rows into a
tracked file outside the archived task directory, so a completed task validates the same
way in any checkout. A stored record is never changed: a write with equal rows is a
no-op and a write with different rows is refused.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import glob
import json
import os
from pathlib import Path
import re
import tempfile

from finalization_support import Refusal, digest, encoded, fsync_dir, pairs_unique, require

RECORD_DIR = '.ai/finalization-records'
SCHEMA_VERSION = 1
FIELDS = ('schema_version', 'task_name', 'origin', 'journal_revision', 'recorded_at',
          'composite_bindings', 'retroactive_bindings')
ORIGINS = ('finish', 'exported')
CHECK = 'record-refused'


@dataclass(frozen=True)
class Written:
    path: Path
    sha256: str
    created: bool


def record_path(root: Path, task_name: str) -> Path:
    require(task_name and '/' not in task_name and task_name not in ('.', '..'), CHECK,
            f'Invalid task name for a record: {task_name!r}')
    return Path(root) / RECORD_DIR / (task_name + '.json')


def journal_revision(data: bytes) -> str:
    return digest(data)


def rows_from_journal(journal: dict) -> tuple[list[dict], list[dict]]:
    composite = [dict(row) for row in journal.get('composite_bindings') or []]
    retroactive = [{key: value for key, value in row.items() if key != 'project_root'}
                   for row in journal.get('retroactive_bindings') or []]
    return composite, retroactive


def build_record(task_name: str, origin: str, revision: str, composite_bindings: list[dict],
                 retroactive_bindings: list[dict], recorded_at: str | None = None) -> dict:
    return {'schema_version': SCHEMA_VERSION, 'task_name': task_name, 'origin': origin,
            'journal_revision': revision,
            'recorded_at': recorded_at or datetime.now(timezone.utc).isoformat(),
            'composite_bindings': [dict(row) for row in composite_bindings],
            'retroactive_bindings': [dict(row) for row in retroactive_bindings]}


def valid(document: object, task_name: str | None = None) -> bool:
    if not isinstance(document, dict) or set(document) != set(FIELDS):
        return False
    if document['schema_version'] != SCHEMA_VERSION or document['origin'] not in ORIGINS:
        return False
    if task_name is not None and document['task_name'] != task_name:
        return False
    if not isinstance(document['task_name'], str) or not isinstance(document['recorded_at'], str):
        return False
    if not (isinstance(document['journal_revision'], str)
            and re.fullmatch(r'[0-9a-f]{64}', document['journal_revision'])):
        return False
    return all(isinstance(document[key], list) and all(isinstance(row, dict) for row in document[key])
               for key in ('composite_bindings', 'retroactive_bindings'))


def _rows(document: dict) -> tuple[list[str], list[str]]:
    return tuple(sorted(json.dumps(row, sort_keys=True) for row in document[key])
                 for key in ('composite_bindings', 'retroactive_bindings'))


def refuse_symlinks(path: Path) -> None:
    """Refuse a record path or either of its directories that is a symbolic link."""
    if path.parent.is_symlink() or path.parent.parent.is_symlink():
        raise Refusal(CHECK, f'Record directory is a symbolic link: {path.parent}')
    if path.is_symlink():
        raise Refusal(CHECK, f'Record path is a symbolic link or directory: {path}')


def read_record(path: Path, task_name: str | None = None, data: bytes | None = None) -> tuple[dict, bytes]:
    """Read a record from its path, or check the content that a checkout will write there."""
    if data is None:
        refuse_symlinks(path)
    try:
        data = path.read_bytes() if data is None else data
        document = json.loads(data, object_pairs_hook=lambda pairs: pairs_unique(pairs))
    except (OSError, ValueError, Refusal) as error:
        raise Refusal(CHECK, f'record is unreadable: {path}: {error}') from error
    require(valid(document, task_name), CHECK, f'record is unreadable: {path}: unknown shape or schema_version')
    return document, data


STALE_TEMPORARY_SECONDS = 3600


def sweep_stale_temporaries(path: Path) -> None:
    """Remove temporary files of this record that a killed writer left behind.

    Only files named for this record and older than the threshold go; a recent one may belong to a
    live concurrent writer, and a failed removal never blocks the write.
    """
    cutoff = datetime.now(timezone.utc).timestamp() - STALE_TEMPORARY_SECONDS
    for leftover in path.parent.glob('.' + glob.escape(path.name) + '.*.tmp'):
        try:
            if leftover.is_file() and not leftover.is_symlink() and leftover.stat().st_mtime < cutoff:
                leftover.unlink()
        except OSError:
            continue


def reconcile(path: Path, record: dict, data: bytes | None = None) -> Written:
    stored, data = read_record(path, record['task_name'], data)
    require(_rows(stored) == _rows(record), CHECK,
            f'Stored record rows differ from the rows to write; the record is immutable: {path}')
    return Written(path, digest(data), False)


def write_record(root: Path, record: dict) -> Written:
    """Create the record atomically and exclusively, or confirm an existing one with equal rows."""
    require(valid(record), CHECK, 'Record to write is malformed')
    path = record_path(root, record['task_name'])
    refuse_symlinks(path)
    if path.is_dir():
        raise Refusal(CHECK, f'Record path is a symbolic link or directory: {path}')
    if path.exists():
        return reconcile(path, record)
    path.parent.mkdir(parents=True, exist_ok=True)
    sweep_stale_temporaries(path)
    data = encoded(record)
    descriptor, name = tempfile.mkstemp(prefix='.' + path.name + '.', suffix='.tmp', dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, 'wb') as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        try:
            os.link(temporary, path)
        except FileExistsError:
            return reconcile(path, record)
        fsync_dir(path.parent)
        return Written(path, digest(data), True)
    finally:
        temporary.unlink(missing_ok=True)
