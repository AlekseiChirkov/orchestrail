"""Keep review records in one private order that no regular operation can change.

A private directory holds the files `00000001.json`, `00000002.json` and so on. Each file is
one canonical record that names the digest of the bytes before it. A new record is installed
under the next number and never replaces a file, so the kernel decides between two writers and
no lock is held. An interruption leaves the complete old or the complete new chain. It can also
leave one empty staging file, which is ignored and never deleted here.

Every operation returns an answer with a status. `appended` and `unchanged` name a success.
`conflict`, `stale_revision`, `stale_head` and `clock_earlier` write nothing. A chain that does
not hold gives `journal_damaged` with one reason, and an unsafe or unreadable directory gives
`journal_unavailable`. Both refusals carry no head, because the head null means an empty journal.
After `journal_unavailable` the record may already be saved, so the caller repeats the same call.
Only malformed input raises, always as `ValueError`.

Each operation opens the directory once and uses only this one. Its place is compared before
the chain is read, before a record is installed and once more at the end, after the directory
was synchronized. A directory that was replaced meanwhile gives `journal_unavailable`. After
the last comparison nothing protects the answer: a replacement between it and the use of the
answer stays unseen until the next operation with the returned head.

An append reads and checks the whole chain, so its time grows with the number of records. With
1500 small records, measured times of one append were between 0.07 and 0.2 seconds.

The chain proves the order of its own records and nothing else. A changed or removed last record
is visible only through an earlier head that the caller supplies. The owner of the files can also
write a complete new chain, which only a head kept elsewhere can show.
"""
from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
import errno
import hashlib
import os
from pathlib import Path
import re
import stat
import sys
from typing import Any

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from atomic_filesystem import install_publication_file, open_publication_file
from delivery_locks import Blocked
import retro_delivery_report as delivery_report
import retro_events
import usage_telemetry_contract as contract

Json = dict[str, Any]

RECORD_LIMIT = 1024 * 1024

_FIELDS = {"schema_version", "kind", "sequence", "previous", "record_kind", "key", "revision",
           "recorded_at", "body"}
_RECORD_NAME = re.compile(r"(?!0{8})[0-9]{8}\.json")
_STAGING_NAME = re.compile(r"\.journal-[0-9a-f]{32}\.tmp")


class _Damaged(Exception):
    """The chain does not hold. The argument is one fixed reason code."""


# Records

def _require(condition: bool) -> None:
    if not condition:
        raise ValueError("invalid input")


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _validate(record: Any) -> None:
    contract._bounded_tree(record)
    contract._fields(record, _FIELDS)
    contract._version(record["schema_version"])
    _require(record["kind"] == "journal_record")
    for name in ("sequence", "revision"):
        _require(type(record[name]) is int and record[name] > 0)
    if record["previous"] is not None:
        contract._hash(record["previous"])
    for name in ("record_kind", "key"):
        _require(isinstance(record[name], str) and record[name] != "")
    contract._timestamp(record["recorded_at"])
    _require(isinstance(record["body"], dict))


def _encoded(record: Json) -> bytes:
    _validate(record)
    return contract.canonical_bytes(record)


def _parsed(data: bytes) -> Json:
    """Return the record of a file whose bytes are exactly its canonical form."""
    try:
        record = contract.parse_json(data)
        if isinstance(record, dict):
            version = record.get("schema_version")
            if type(version) is int and version != 1:
                raise _Damaged("unsupported_version")
        _require(_encoded(record) == data)
    except (ValueError, RecursionError):
        raise _Damaged("record_invalid") from None
    return record


def _is_equal(saved: Json, candidate: Json) -> bool:
    """Compare the canonical forms, which keep types apart and sort the sets of the contract."""
    return _encoded({**saved, "body": candidate["body"]}) == _encoded(saved)


def _head(rows: list[Json]) -> str | None:
    return rows[-1]["digest"] if rows else None


def _file_name(number: int) -> str:
    return f"{number:08}.json"


def _entry(directory: int, name: str) -> os.stat_result | None:
    """Describe a directory entry itself, or return None without one."""
    try:
        return os.stat(name, dir_fd=directory, follow_symlinks=False)
    except FileNotFoundError:
        return None


def _is_private_file(info: os.stat_result) -> bool:
    return (stat.S_ISREG(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o600
            and info.st_uid == os.geteuid())


def _is_record_file(info: os.stat_result) -> bool:
    return _is_private_file(info) and info.st_nlink == 1 and info.st_size <= RECORD_LIMIT


class Journal:
    """The records of one private directory. The caller passes the time.

    The directory is checked and the chain is read again for each operation.
    """

    def __init__(self, directory: str | os.PathLike[str]) -> None:
        _require(isinstance(directory, (str, os.PathLike)))
        try:
            path = os.fspath(directory)
        except Exception:
            raise ValueError("invalid input") from None
        delivery_report._require_path(path)
        self._directory = Path(path)

    def records(self) -> Json:
        """Return every record with its digest in the order of the numbers, and the head."""
        def read(directory: int) -> Json:
            rows = self._load(directory)
            return {"status": "unchanged", "records": rows, "head": _head(rows)}
        return self._answer(read)

    def head(self) -> Json:
        """Return the digest of the last record, or null for an empty journal."""
        return self._answer(
            lambda directory: {"status": "unchanged", "head": _head(self._load(directory))})

    def append(self, record_kind: str, key: str, revision: int, body: Json, now: str,
               expected_head: str | None) -> Json:
        """Save the next record once, or find the equal saved one.

        The expected head null means an empty journal. An equal retry is accepted with every
        head that the chain knows, because its caller may not have seen the first answer.

        With the expected head null, an empty directory in place of the journal looks like a new
        journal, so the first record is saved again as `appended`. A caller that already has a
        head passes it and gets `stale_head`.
        """
        candidate = {"schema_version": 1, "kind": "journal_record", "sequence": 1,
                     "previous": expected_head, "record_kind": record_kind, "key": key,
                     "revision": revision, "recorded_at": now, "body": body}
        _encoded(candidate)
        return self._answer(lambda directory: self._append(directory, candidate))

    def _append(self, directory: int, candidate: Json) -> Json:
        rows = self._load(directory)
        answer = self._settled(directory, rows, candidate)
        if answer is not None:
            return answer
        number = len(rows) + 1
        data = _encoded({**candidate, "sequence": number})
        _require(len(data) <= RECORD_LIMIT)
        if not self._install(directory, number, data):
            # A faster writer took the number. Its record can be the same one.
            rows = self._load(directory)
            return (self._settled(directory, rows, candidate)
                    or {"status": "stale_head", "head": _head(rows)})
        os.fsync(directory)
        digest = _digest(data)
        return {"status": "appended", "head": digest, "digest": digest, "record": _parsed(data)}

    def _settled(self, directory: int, rows: list[Json], candidate: Json) -> Json | None:
        """Return the answer that needs no new record, or None if the candidate comes next."""
        head, expected = _head(rows), candidate["previous"]
        same = [row for row in rows if all(row["record"][name] == candidate[name]
                                           for name in ("record_kind", "key"))]
        # The chain holds the revisions of one key in order, from the first one.
        saved = same[candidate["revision"] - 1] if candidate["revision"] <= len(same) else None
        is_known = expected is None or any(row["digest"] == expected for row in rows)
        if saved is not None and is_known and _is_equal(saved["record"], candidate):
            # An earlier writer may have stopped before its record was durable.
            self._sync_record(directory, saved["record"]["sequence"])
            os.fsync(directory)
            return {"status": "unchanged", "head": head, **saved}
        status = None
        if expected != head:
            status = "stale_head"
        elif saved is not None:
            status = "conflict"
        elif candidate["revision"] != len(same) + 1:
            status = "stale_revision"
        elif rows and (contract._instant(candidate["recorded_at"])
                       < contract._instant(rows[-1]["record"]["recorded_at"])):
            status = "clock_earlier"
        return None if status is None else {"status": status, "head": head}

    def _answer(self, operation: Callable[[int], Json]) -> Json:
        """Run an operation in the opened directory, which must still be in place afterwards."""
        try:
            directory = os.open(self._directory,
                                os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
            try:
                self._check_place(directory)
                try:
                    answer = operation(directory)
                except _Damaged as damage:
                    answer = {"status": "journal_damaged", "reasons": [str(damage)]}
                self._check_place(directory)
                return answer
            finally:
                os.close(directory)
        except (Blocked, OSError):
            return {"status": "journal_unavailable"}

    # Files

    def _check_place(self, directory: int) -> None:
        """Require that the opened directory is in place, private and outside every store.

        The event registry refuses a log store, a checkout and a Git directory when it is
        opened, and it writes nothing then.
        """
        retro_events.Registry(self._directory)
        if not os.path.samestat(os.fstat(directory), self._directory.lstat()):
            raise OSError(errno.ESTALE, "the journal directory was replaced")

    def _load(self, directory: int) -> list[Json]:
        """Read the chain and stop at the first defect in the order of the numbers.

        Each number is opened by its name, so a listing during a write cannot show a false gap.
        """
        rows: list[Json] = []
        revisions: dict[tuple[str, str], int] = {}
        for number in range(1, self._last_number(directory) + 1):
            data = self._read(directory, number)
            record = _parsed(data)
            if record["sequence"] != number or record["previous"] != _head(rows):
                raise _Damaged("chain_broken")
            if rows and (contract._instant(record["recorded_at"])
                         < contract._instant(rows[-1]["record"]["recorded_at"])):
                raise _Damaged("time_earlier")
            name = record["record_kind"], record["key"]
            if record["revision"] != revisions.get(name, 0) + 1:
                raise _Damaged("revision_order")
            revisions[name] = record["revision"]
            rows.append({"digest": _digest(data), "record": record})
        return rows

    def _last_number(self, directory: int) -> int:
        """Return the highest number, and refuse every entry that is not part of a journal."""
        last = 0
        for name in os.listdir(directory):
            if _RECORD_NAME.fullmatch(name):
                last = max(last, int(name[:8]))
            elif not (_STAGING_NAME.fullmatch(name) and self._is_leftover(directory, name)):
                raise _Damaged("foreign_entry")
        return last

    @staticmethod
    def _is_leftover(directory: int, name: str) -> bool:
        """Tell whether a staging name is an empty private file or is already gone again.

        A private file without a link is gone too, whatever its size. macOS can still describe
        a file while its name is removed, and its writer may have filled it by then.
        """
        info = _entry(directory, name)
        return info is None or _is_private_file(info) and 0 in (info.st_nlink, info.st_size)

    @contextmanager
    def _opened_record(self, directory: int, number: int) -> Iterator[int]:
        """Open a saved record. A file that no writer leaves is damage and no reading error."""
        name = _file_name(number)
        try:
            descriptor = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC,
                                 dir_fd=directory)
        except FileNotFoundError:
            raise _Damaged("record_missing") from None
        except OSError:
            # A link, a socket or a file without the read permission cannot be opened at all.
            info = _entry(directory, name)
            if info is not None and not _is_record_file(info):
                raise _Damaged("record_invalid") from None
            raise
        try:
            if not _is_record_file(os.fstat(descriptor)):
                raise _Damaged("record_invalid")
            yield descriptor
        finally:
            os.close(descriptor)

    def _read(self, directory: int, number: int) -> bytes:
        data = bytearray()
        with self._opened_record(directory, number) as descriptor:
            while len(data) <= RECORD_LIMIT:
                part = os.read(descriptor, RECORD_LIMIT + 1 - len(data))
                if not part:
                    break
                data += part
        return bytes(data)

    def _sync_record(self, directory: int, number: int) -> None:
        with self._opened_record(directory, number) as descriptor:
            os.fsync(descriptor)

    def _install(self, directory: int, number: int, data: bytes) -> bool:
        """Install a durable file under a free number, or return False if the number is taken."""
        if number > 1:
            # A record is durable only together with every record before it.
            self._sync_record(directory, number - 1)
        descriptor = open_publication_file(directory, "journal")
        try:
            os.fchmod(descriptor, 0o600)
            remaining = memoryview(data)
            while remaining:
                remaining = remaining[os.write(descriptor, remaining):]
            os.fsync(descriptor)
            return self._publish(descriptor, directory, _file_name(number))
        finally:
            os.close(descriptor)

    def _publish(self, descriptor: int, directory: int, name: str) -> bool:
        self._check_place(directory)
        # The clone call of macOS would follow a dangling link instead of refusing its name.
        if _entry(directory, name) is not None:
            return False
        try:
            install_publication_file(descriptor, directory, name)
        except FileExistsError:
            return False
        return True
