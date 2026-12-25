#!/usr/bin/env python3
"""Remember one passed contract validation so that sync can reuse it for the same inputs.

Every doubt ends in exit status 1, and the caller then runs the validator.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import stat
import subprocess
import sys
import tempfile
import time


VERSION = 1
MAX_AGE_SECONDS = 24 * 3600
MAX_RECORD_BYTES = 4096
# Untracked generated output that no check reads as input. Tracked files always count.
SKIPPED_NAMES = frozenset({b"__pycache__", b".DS_Store"})
SKIPPED_PREFIXES = (b"output/", b"logs/runs/", b"logs/.active/")
TOOLS = ("bash", "python3", "git", "jq", "flock", "awk", "sed", "grep", "find", "perl", "node", "shellcheck")


class Unavailable(Exception):
    """The inputs or the record cannot be trusted."""


def _git(root: Path, *arguments: str) -> bytes:
    environment = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
    return subprocess.run(
        ["git", "-C", str(root), *arguments], check=True, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=environment, timeout=60,
    ).stdout


def _entry(path: Path) -> list[object]:
    try:
        info = path.lstat()
    except (FileNotFoundError, NotADirectoryError):
        return ["missing"]
    if stat.S_ISLNK(info.st_mode):
        return ["link", os.fsencode(os.readlink(path)).hex()]
    if not stat.S_ISREG(info.st_mode):
        raise Unavailable(f"unsupported source entry: {path}")
    return ["file", stat.S_IMODE(info.st_mode), hashlib.sha256(path.read_bytes()).hexdigest()]


def _tool(name: str) -> list[object] | None:
    found = shutil.which(name)
    if found is None:
        return None
    path = os.path.realpath(found)
    info = os.stat(path)
    return [path, info.st_size, info.st_mtime_ns]


def _private_patterns() -> list[object]:
    """Follow the validator's choice of the local pattern file."""
    selected = os.environ.get("ORCHESTRAIL_HYGIENE_DENYLIST")
    if selected is None:
        config = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.environ.get("HOME", ""), ".config")
        selected = os.path.join(config, "orchestrail/hygiene-patterns.txt")
    return [selected, _entry(Path(os.path.realpath(selected)))]


def fingerprint(root: Path) -> str:
    """Digest the commit, the index, every file and the programs that the validator uses."""
    if os.path.realpath(os.fsdecode(_git(root, "rev-parse", "--show-toplevel").removesuffix(b"\n"))) != str(root):
        raise Unavailable("the source is not the root of a Git checkout")
    names = set(_git(root, "ls-files", "-z", "--cached").split(b"\0"))
    # Without exclude options this also lists ignored files.
    for name in _git(root, "ls-files", "-z", "--others").split(b"\0"):
        if not name.startswith(SKIPPED_PREFIXES) and not SKIPPED_NAMES.intersection(name.split(b"/")):
            names.add(name)
    names.discard(b"")
    files = [[name.hex(), _entry(root / os.fsdecode(name))] for name in sorted(names)]
    inputs = {
        "version": VERSION,
        "root": os.fsencode(root).hex(),
        "head": _git(root, "rev-parse", "--verify", "HEAD").decode("ascii").strip(),
        "index": hashlib.sha256(_git(root, "ls-files", "-z", "--stage")).hexdigest(),
        "files": files,
        "patterns": _private_patterns(),
        "platform": [platform.platform(), sys.version],
        "tools": {name: _tool(name) for name in TOOLS},
        "settings": sorted((name, value) for name, value in os.environ.items()
                           if name.startswith("ORCHESTRAIL_") and name != "ORCHESTRAIL_HOME"),
    }
    return hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()


def record_path() -> Path:
    state = os.environ.get("XDG_STATE_HOME") or os.path.join(os.environ.get("HOME", ""), ".local/state")
    if not os.path.isabs(state):
        raise Unavailable("the state directory is not absolute")
    return Path(state) / "orchestrail/validation.json"


def passed_age(expected: str) -> int:
    """Return the age in seconds of a trusted record for exactly these inputs."""
    descriptor = os.open(record_path(), os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o022:
            raise Unavailable("the record is not private")
        payload = stream.read(MAX_RECORD_BYTES + 1)
    if len(payload) > MAX_RECORD_BYTES:
        raise Unavailable("the record is too large")
    record = json.loads(payload)
    if not isinstance(record, dict) or record.keys() != {"version", "fingerprint", "passed_at"}:
        raise Unavailable("the record has another shape")
    passed_at = record["passed_at"]
    if record["version"] != VERSION or type(passed_at) is not int or record["fingerprint"] != expected:
        raise Unavailable("the record describes other inputs")
    age = int(time.time()) - passed_at
    if not 0 <= age <= MAX_AGE_SECONDS:
        raise Unavailable("the record is out of date")
    return age


def save(value: str) -> None:
    path = record_path()
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=".validation.", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w") as stream:
            json.dump({"version": VERSION, "fingerprint": value, "passed_at": int(time.time())}, stream)
        os.replace(temporary, path)
    except BaseException:
        os.unlink(temporary)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("fingerprint", help="print the digest of the current inputs"
                        ).add_argument("--from", dest="source", type=Path, required=True)
    commands.add_parser("check", help="succeed when these inputs passed recently"
                        ).add_argument("--fingerprint", required=True)
    saving = commands.add_parser("save", help="record a pass if the inputs are still the same")
    saving.add_argument("--from", dest="source", type=Path, required=True)
    saving.add_argument("--fingerprint", required=True)
    commands.add_parser("drop", help="remove the record")
    args = parser.parse_args()
    try:
        if args.command == "fingerprint":
            print(fingerprint(Path(os.path.realpath(args.source))))
        elif args.command == "check":
            print(f"{passed_age(args.fingerprint) // 60} min ago")
        elif args.command == "save":
            if fingerprint(Path(os.path.realpath(args.source))) != args.fingerprint:
                raise Unavailable("the inputs changed during validation")
            save(args.fingerprint)
        else:
            record_path().unlink(missing_ok=True)
    except (Unavailable, OSError, ValueError, RecursionError, subprocess.SubprocessError) as error:
        print(f"validation record: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
