"""Run the pinned CodeGraph CLI against a verified private source projection."""

from collections.abc import Callable
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import stat
from subprocess import CompletedProcess
import time
from typing import Any, TypedDict, TypeVar

import codegraph_cache as cache
import codegraph_scope as scope
from codegraph_release import VERSION


Runner = Callable[..., CompletedProcess[bytes]]
JsonContainer = TypeVar("JsonContainer", dict, list)


class Match(TypedDict):
    path: str
    start_line: int
    end_line: int
    text: str


class ProviderError(Exception):
    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


def require(condition: bool, reason: str = "provider-error") -> None:
    if not condition:
        raise ProviderError(reason)


def environment(projection: Path) -> dict[str, str]:
    # A non-directory home prevents discovery or creation of a user profile.
    return {"PATH": os.defpath, "HOME": os.devnull, "XDG_CONFIG_HOME": os.devnull,
            "XDG_CACHE_HOME": os.devnull, "XDG_STATE_HOME": os.devnull,
            "CODEGRAPH_TELEMETRY": "0", "DO_NOT_TRACK": "1", "CODEGRAPH_NO_WATCH": "1",
            "NODE_DISABLE_COMPILE_CACHE": "1", "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CEILING_DIRECTORIES": str(projection.parent),
            "LANG": "C.UTF-8", "NO_COLOR": "1"}


def object_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = {}
    for key, value in pairs:
        require(key not in result)
        result[key] = value
    return result


def decoded(raw: bytes, kind: type[JsonContainer]) -> JsonContainer:
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=object_pairs,
                           parse_constant=lambda _: require(False))
    except (ValueError, RecursionError):
        raise ProviderError("provider-error") from None
    require(isinstance(value, kind))
    return value


def projected_bytes(projection: Path, relative: str, deadline: float) -> bytes:
    path = projection / relative
    with scope.directory(path.parent) as parent:
        info = os.stat(path.name, dir_fd=parent, follow_symlinks=False)
        cache.private(info, stat.S_ISREG)
        return scope.read_entry(parent, path.name, scope.stamp(info), scope.SOURCE_LIMIT,
                                deadline, "index-unavailable")


def check_projection(projection: Path, snapshot: scope.Snapshot, deadline: float, *,
                     initialized: bool, staged: bool = False) -> dict[str, bytes]:
    """Bind every projected byte and path to the current session snapshot before use."""
    allowed = set(snapshot.paths)
    directories = {parent.as_posix() for path in allowed for parent in Path(path).parents}
    hashes = {}
    metadata_files = set()

    def walk_error(error: OSError) -> None:
        raise error

    with scope.directory(projection) as root:
        cache.private(os.fstat(root), stat.S_ISDIR)
        for folder, children, files, fd in os.fwalk(".", dir_fd=root, onerror=walk_error):
            cache.remaining(deadline)
            parent = Path(folder)
            metadata = initialized and parent.parts[:1] == (".codegraph",)
            for name in children:
                path = parent / name
                cache.private(os.stat(name, dir_fd=fd, follow_symlinks=False), stat.S_ISDIR)
                require((initialized and path == Path(".codegraph"))
                        or path.as_posix() in directories, "index-unavailable")
            for name in files:
                cache.remaining(deadline)
                path = (parent / name).as_posix()
                info = os.stat(name, dir_fd=fd, follow_symlinks=False)
                cache.private(info, stat.S_ISREG)
                if metadata:
                    metadata_files.add(name)
                    allowed_metadata = {".gitignore", "codegraph.db"}
                    if staged:
                        allowed_metadata.update({"codegraph.db-wal", "codegraph.db-shm", "codegraph.db-journal"})
                    require(name in allowed_metadata, "index-unavailable")
                    if name == ".gitignore":
                        require(scope.read_entry(fd, name, scope.stamp(info), 2, deadline,
                                                 "index-unavailable") == b"*\n", "index-unavailable")
                else:
                    require(path in allowed, "index-unavailable")
                    body = scope.read_entry(fd, name, scope.stamp(info), scope.SOURCE_LIMIT,
                                            deadline, "index-unavailable")
                    hashes[path] = hashlib.sha256(body).digest()
        cache.same_path(projection, root)
    if initialized:
        require("codegraph.db" in metadata_files, "index-unavailable")
        require(staged or ".gitignore" in metadata_files, "index-unavailable")
    require(hashes.keys() == allowed, "index-unavailable")
    digest = hashlib.sha256()
    for path in snapshot.paths:
        digest.update(path.encode() + b"\0" + hashes[path])
    require(digest.hexdigest() == snapshot.snapshot_id, "stale")
    return hashes


def checkpoint(projection: Path, deadline: float) -> None:
    db = projection / ".codegraph/codegraph.db"
    try:
        with scope.directory(db.parent) as parent:
            cache.private(os.fstat(parent), stat.S_ISDIR)
            cache.private(os.stat(db.name, dir_fd=parent, follow_symlinks=False), stat.S_ISREG)
            with closing(sqlite3.connect(db.as_uri() + "?mode=rw", uri=True,
                                         timeout=cache.remaining(deadline))) as connection:
                connection.set_progress_handler(lambda: int(time.monotonic() >= deadline), 1000)
                require(connection.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()[0] == 0,
                        "index-unavailable")
                require(connection.execute("PRAGMA journal_mode=DELETE").fetchone() == ("delete",),
                        "index-unavailable")
    except sqlite3.Error:
        cache.remaining(deadline)
        raise ProviderError("index-unavailable") from None


def check_status(status: dict[str, Any], projection: Path, snapshot: scope.Snapshot) -> None:
    require(isinstance(status.get("projectPath"), str) and isinstance(status.get("indexPath"), str))
    require(status["projectPath"] == str(projection) and
            status["indexPath"] == str(projection / ".codegraph") and
            status.get("worktreeMismatch") is None, "root-mismatch")
    index = status.get("index")
    require(isinstance(index, dict) and isinstance(index.get("state"), str))
    require(status.get("initialized") is True and status.get("version") == VERSION and
            status.get("rebuildInProgress") is False and index["state"] == "complete" and
            index.get("reindexRecommended") is False and not status.get("unparsedLanguages") and
            index.get("builtWithVersion") == VERSION, "index-unavailable")
    pending = status.get("pendingChanges")
    require(isinstance(pending, dict))
    for table, keys in ((pending, ("added", "modified", "removed")),
                        (index, ("pendingRefs", "filesWithParseErrors", "filesNeedingReindex",
                                 "filesOverSizeLimit"))):
        for key in keys:
            require(type(table.get(key)) is int)
            require(table[key] == 0, "index-unavailable")
    require(type(status.get("fileCount")) is int)
    require(status["fileCount"] == len(snapshot.paths), "index-unavailable")


def verified_lines(lines: list[str], content: str) -> list[str]:
    source = "\n".join(lines)
    if content == source:
        return lines
    # The pinned CLI keeps the full symbol range but slices long blocks at
    # 1500 JavaScript UTF-16 code units, possibly splitting a surrogate pair.
    encoded = source.encode("utf-16-le")
    limit = 1500 * 2
    require(len(encoded) > limit)
    prefix = encoded[:limit].decode("utf-16-le", "surrogatepass")
    require(content == prefix + "\n... (truncated) ...")
    # Never publish a partial line or the provider's synthetic marker.
    return lines[:prefix.count("\n")]


class Provider:
    def __init__(self, launcher: Path, snapshot: scope.Snapshot, deadline: float) -> None:
        self.launcher = str(launcher)
        self.snapshot = snapshot
        self.deadline = deadline

    def run(self, runner: Runner, projection: Path, *args: str | Path) -> bytes:
        try:
            return runner([self.launcher, *map(str, args)], env=environment(projection),
                          max_output_bytes=cache.OUTPUT_LIMIT).stdout
        except cache.CacheError as error:
            if error.reason == "output-limit":
                # Only a verified match set can yield the public output-limit
                # reason. Oversize raw provider traffic is unverifiable.
                raise ProviderError("provider-error") from None
            raise

    def build(self, projection: Path, runner: Runner) -> None:
        check_projection(projection, self.snapshot, self.deadline, initialized=False)
        self.run(runner, projection, "init", "--yes", "--local-only", projection)
        check_projection(projection, self.snapshot, self.deadline, initialized=True, staged=True)
        # The pinned local-only format contains exactly this marker. CodeGraph
        # can repair a missing marker even on a read-only open, so initialize it
        # here under the writer lease and verify its bytes on every later use.
        marker = projection / ".codegraph/.gitignore"
        try:
            with marker.open("xb") as stream:
                stream.write(b"*\n")
        except FileExistsError:
            pass
        # Read-only CodeGraph still opens SQLite's journal. Publish a standalone
        # database that requires no WAL or shared-memory files on later reads.
        checkpoint(projection, self.deadline)
        check_projection(projection, self.snapshot, self.deadline, initialized=True)
        status = decoded(self.run(runner, projection, "status", "--json", projection), dict)
        check_status(status, projection, self.snapshot)
        rows = decoded(self.run(runner, projection, "files", "--path", projection, "--json"), list)
        paths = set()
        for row in rows:
            require(isinstance(row, dict) and isinstance(row.get("path"), str)
                    and isinstance(row.get("errors"), list))
            require(not row["errors"], "index-unavailable")
            require(row["path"] not in paths)
            paths.add(row["path"])
        require(paths == set(self.snapshot.paths), "index-unavailable")

    def explore(self, projection: Path, question: str, *, writer: Runner | None = None) -> list[Match]:
        hashes = check_projection(projection, self.snapshot, self.deadline, initialized=True)
        with scope.directory(projection) as directory:
            # Cold queries use the builder's lease-owning process supervisor.
            # A published read-only generation needs only its directory handle.
            runner = writer or cache.ManagedWriter(projection, [directory], self.deadline).run
            if writer is not None:
                database = cache.database_digest(directory, self.deadline)
                require(database is not None, "index-unavailable")
            try:
                raw = self.run(runner, projection, "context", "--path", projection,
                               "--format", "json", "--max-nodes", "12", "--", question)
            except cache.CacheError as error:
                if error.reason == "index-unavailable":
                    raise ProviderError("provider-error") from None
                raise
            if writer is not None:
                require(cache.database_digest(directory, self.deadline) == database, "index-unavailable")
        check_projection(projection, self.snapshot, self.deadline, initialized=True)
        context = decoded(raw, dict)
        require(context.get("query") == question)
        blocks = context.get("codeBlocks")
        require(isinstance(blocks, list))
        for key in ("nodes", "entryPoints", "relatedFiles", "edges"):
            require(isinstance(context.get(key), list))
        for node in context["nodes"] + context["entryPoints"]:
            require(isinstance(node, dict) and isinstance(node.get("filePath"), str)
                    and node["filePath"] in hashes)
        require(all(isinstance(path, str) and path in hashes for path in context["relatedFiles"]))
        matches: list[Match] = []
        for block in blocks:
            require(isinstance(block, dict))
            path, start, end = block.get("filePath"), block.get("startLine"), block.get("endLine")
            require(isinstance(path, str) and path in hashes and type(start) is int and
                    type(end) is int and 0 < start <= end and isinstance(block.get("content"), str))
            body = projected_bytes(projection, path, self.deadline)
            require(hashlib.sha256(body).digest() == hashes[path], "stale")
            try:
                lines = body.decode("utf-8").split("\n")
            except UnicodeError:
                raise ProviderError("provider-error") from None
            require(end <= len(lines))
            excerpt = verified_lines(lines[start - 1:end], block["content"])
            if not excerpt:
                continue
            end = start + len(excerpt) - 1
            text = "\n".join(f"{number}\t{line}" for number, line in enumerate(excerpt, start))
            matches.append(Match(path=path, start_line=start, end_line=end, text=text))
        return matches
