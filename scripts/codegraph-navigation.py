#!/usr/bin/env python3
"""Ensure or explore a verified managed index. Read the session scope from stdin."""

import time

STARTED = time.monotonic()

from collections.abc import Sequence
import json
import os
from pathlib import Path
import platform
import re
import select
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import codegraph_cache as cache
from codegraph_provider import Match, Provider, ProviderError, Runner, check_projection
from codegraph_release import ReleaseError, ensure_release, release_for
import codegraph_scope as scope


CAP = 8192


class Syntax(Exception):
    pass


def arguments(argv: list[str]) -> tuple[str, str, str | None, float]:
    if not argv or argv[0] not in ("ensure", "explore"):
        raise Syntax()
    operation, options = argv[0], argv[1:]
    question = None
    if operation == "explore":
        if len(options) < 2 or options[-2] != "--" or not options[-1].strip():
            raise Syntax()
        question = options[-1]
        try:
            question.encode("utf-8")
        except UnicodeError:
            raise Syntax() from None
        options = options[:-2]
    if len(options) not in (2, 4):
        raise Syntax()
    fields = dict(zip(options[::2], options[1::2]))
    if len(fields) * 2 != len(options) or "--root" not in fields or fields.keys() - {"--root", "--budget-ms"}:
        raise Syntax()
    budget = 120_000 if operation == "ensure" else 20_000
    if "--budget-ms" in fields:
        value = fields["--budget-ms"]
        if not re.fullmatch(r"[0-9]+", value) or not (digits := value.lstrip("0")):
            raise Syntax()
        if len(digits) <= len(str(budget)):
            budget = min(budget, int(digits))
    return operation, fields["--root"], question, STARTED + budget / 1000


def read_scope(deadline: float) -> bytes:
    data = bytearray()
    fd = sys.stdin.fileno()
    while len(data) <= scope.POLICY_LIMIT:
        ready, _, _ = select.select([fd], [], [], cache.remaining(deadline))
        if not ready:
            raise ProviderError("timeout")
        chunk = os.read(fd, min(scope.CHUNK, scope.POLICY_LIMIT + 1 - len(data)))
        if not chunk:
            return bytes(data)
        data.extend(chunk)
    raise ProviderError("scope-unverified")


def encode(root: Path | None, status: str, reason: str | None = None,
           matches: Sequence[Match] = ()) -> bytes:
    record = dict(version=1, root=None if root is None else str(root), status=status,
                  reason=reason, matches=matches)
    return json.dumps(record, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n"


def verify_current(request: str, declaration: bytes, expected: scope.Snapshot, deadline: float) -> None:
    try:
        current = scope.build_snapshot(request, declaration, deadline=deadline)
    except scope.ScopeError as error:
        if error.reason in {"unsupported-input", "invalid-root"}:
            raise ProviderError("stale") from None
        raise
    if current != expected:
        raise ProviderError("stale")


def confirmed_generation(projection: Path, snapshot: scope.Snapshot, release: str, deadline: float) -> None:
    # Reopen only the generation already returned by ensure_index. A replacement
    # must pass that service on a subsequent invocation; never rebuild twice here.
    try:
        with scope.directory(snapshot.root) as root:
            root_id = cache.physical_id(root)
        common_id = None
        if snapshot.common_dir is not None:
            with scope.directory(snapshot.common_dir) as common:
                common_id = cache.physical_id(common)
    except (FileNotFoundError, NotADirectoryError):
        raise ProviderError("stale") from None
    binding = cache.digest_binding(snapshot, root_id, common_id, release)
    try:
        with scope.directory(projection.parent) as entry:
            record = cache.read_record(entry, snapshot.root)
            current = cache.published(entry, projection.parent, record, binding, deadline)
    except PermissionError:
        raise
    except (OSError, ValueError):
        raise ProviderError("index-unavailable") from None
    if current != projection:
        reason = "stale" if record["current"] and record["current"]["binding"] != binding else "index-unavailable"
        raise ProviderError(reason)


def inherited_lease() -> int | None:
    raw = os.environ.get("ORCHESTRAIL_CODEGRAPH_PARENT_LEASE_FD")
    if raw is None:
        return None
    if not re.fullmatch(r"[0-9]{1,9}", raw) or int(raw) < 3:
        raise ProviderError("busy")
    return int(raw)


def run(argv: list[str]) -> bytes:
    _, request, question, deadline = arguments(argv)
    root = None
    try:
        root = scope.physical_root(request, verify_spelling=True)
        declaration = read_scope(deadline)
        snapshot = scope.build_snapshot(root, declaration, deadline=deadline)
        root = snapshot.root
        cache_home = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
        store = cache.cache_location(root, cache_home / "orchestrail" / "codegraph")
        release = release_for(platform.system(), platform.machine())
        launcher = ensure_release(store, deadline=deadline, allow_download=True)
        if not launcher.is_file():
            raise ProviderError("cli-unavailable")
        if not os.access(launcher, os.X_OK):
            raise ProviderError("permission-denied")
        provider = Provider(launcher, snapshot, deadline)
        def response(projection: Path, writer: Runner | None = None) -> bytes:
            if question is None:
                check_projection(projection, snapshot, deadline, initialized=True)
                return encode(snapshot.root, "ready")
            matches = provider.explore(projection, question, writer=writer)
            if not matches:
                return encode(snapshot.root, "unavailable", "no-match")
            data = encode(snapshot.root, "ok", matches=matches)
            if len(data) > CAP:
                return encode(snapshot.root, "unavailable", "output-limit")
            return data

        prepared: bytes | None = None

        def build(projection: Path, writer: Runner) -> None:
            nonlocal prepared
            provider.build(projection, writer)
            prepared = response(projection, writer)
            verify_current(request, declaration, snapshot, deadline)

        projection = cache.ensure_index(root, declaration, store, release.sha256, build,
                                        deadline=deadline, parent_lease_fd=inherited_lease())
        if prepared is not None:
            # ensure_index ran the query and verified the final snapshot under
            # its writer lease before publishing the generation atomically.
            return prepared
        confirmed_generation(projection, snapshot, release.sha256, deadline)
        data = response(projection)
        if question is not None:
            confirmed_generation(projection, snapshot, release.sha256, deadline)
        verify_current(request, declaration, snapshot, deadline)
        cache.remaining(deadline)
        return data
    except (ProviderError, ReleaseError, scope.ScopeError, cache.CacheError) as error:
        return encode(None if error.reason == "invalid-root" else root, "unavailable", error.reason)
    except PermissionError:
        return encode(root, "unavailable", "permission-denied")
    except (FileNotFoundError, NotADirectoryError):
        # A published generation can disappear after the read-only ownership
        # check and before the next descriptor open.
        return encode(root, "unavailable", "index-unavailable")


def main() -> int:
    os.umask(0o077)
    try:
        data = run(sys.argv[1:])
        sys.stdout.buffer.write(data)
        return 0
    except Syntax:
        sys.stderr.write("Invalid navigation command or arguments.\n")
        return 2
    except Exception:
        sys.stderr.write("Navigation command failed.\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())
