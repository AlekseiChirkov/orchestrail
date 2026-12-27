"""Offline qualification of scoped Codex runtime capabilities. See procedure-runtime-qualification."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import stat
import subprocess
import sys
import tempfile
import time

CAPABILITIES = ("sub-agents", "agent-messaging", "git")
PROBE_VERSION = 1
STAMP = "%Y-%m-%dT%H:%M:%SZ"
SUPPORT = "runtime-requalification: supported"
CHALLENGE = r"[a-f0-9]{32}"
RUNTIME = r".+ with codex-cli (\S+) on ([^,]+) ([^,\s]+) ([^,\s]+)(?:, Git (\S+))?"


def finish(outcome, code=0, reason=None, **fields):
    print(json.dumps(dict(outcome=outcome, reasons=[reason] if reason else [], **fields)))
    raise SystemExit(code)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        finish("invalid", 2, "invalid-invocation")


def arguments():
    parser = Parser(add_help=False, allow_abbrev=False)
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ("status", "begin", "commit", "complete", "abort"):
        command = commands.add_parser(action, add_help=False, allow_abbrev=False)
        if action in ("status", "begin"):
            command.add_argument("--declaration", required=True, type=Path)
        else:
            command.add_argument("--challenge", required=True)
        if action == "commit":
            command.add_argument("--commitment", required=True)
        if action == "abort":
            command.add_argument("--reason", required=True,
                                 choices=("worker-dispatch-failed", "worker-no-response"))
    args = parser.parse_args()
    if hasattr(args, "challenge") and not re.fullmatch(CHALLENGE, args.challenge):
        parser.error("invalid challenge")
    return args


def run(*command, cwd="/"):
    # No inherited Git directory, configuration, templates, hooks or signing settings.
    return subprocess.run(command, cwd=cwd, check=True, capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, timeout=10,
                          env={"PATH": os.environ.get("PATH", os.defpath), "LC_ALL": "C",
                               "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
                               "GIT_ALLOW_PROTOCOL": ""}).stdout.strip()


def runtime():
    try:
        client = os.environ["CODEX_VERSION"]
        name = run("uname", "-s")
        if name == "Darwin":
            name, version = run("sw_vers", "-productName"), run("sw_vers", "-productVersion")
        else:
            version = run("uname", "-r")
        identity = dict(harness="codex", client_version=client, os_name=name, os_version=version,
                        arch=run("uname", "-m"), git_version=run("git", "--version").split()[2])
        if all(re.fullmatch(r"[A-Za-z0-9._+-]{1,128}", value) for value in identity.values()):
            return identity
    except (OSError, IndexError, KeyError, ValueError, subprocess.SubprocessError):
        pass
    finish("unavailable", 3, "runtime-identity-unavailable", capability=None)


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def declaration(path, identity):
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
        lines = []
    records = []
    mismatch = None
    starts = [n for n, line in enumerate(lines) if re.match(r"^(?:name:|#+\s)", line)]
    for name in CAPABILITIES:
        matches = [(i, j) for i, j in zip(starts, starts[1:] + [len(lines)])
                   if lines[i] == "name: " + name]
        block = lines[slice(*matches[0])] if len(matches) == 1 else []
        if [line for line in block if line.startswith("state:")] != ["state: yes"]:
            finish("rejected", 1, "record-not-eligible", capability=name, identity=identity)
        while not block[-1].strip():
            block.pop()
        records.append("\n".join(block))
        runtimes = [line for line in block if line.startswith("runtime:")]
        match = re.fullmatch("runtime: " + RUNTIME, runtimes[0]) if len(runtimes) == 1 else None
        keys = ("client_version", "os_name", "os_version", "arch", "git_version")
        if not match or any(v is not None and identity[k] != v for k, v in zip(keys, match.groups())):
            mismatch = mismatch or name
    if SUPPORT not in lines[:next(i for i in starts if lines[i].startswith("name:"))]:
        finish("unavailable", 3, "requalification-disabled", capability=None, identity=identity)
    return digest("\n".join(records)), mismatch


def private(path, create=False):
    if create:
        path.mkdir(mode=0o700, exist_ok=True)
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o700:
        raise OSError("unsafe directory")


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate field")
    return result


def read(path):
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        info = os.fstat(stream.fileno())
        if (not stat.S_ISREG(info.st_mode) or stat.S_IMODE(info.st_mode) != 0o600
                or info.st_uid != os.getuid() or info.st_size > 8192):
            raise ValueError("unsafe file")
        return json.loads(stream.read().decode("utf-8"), object_pairs_hook=unique)


def publish(path, data):
    fd, temporary = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w") as stream:
            stream.write(canonical(data))
            stream.flush()
            os.fsync(fd)
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def stored(path, expected):
    try:
        private(path.parent)
        data = read(path)
        stamp = data.pop("verified_at")
        return (datetime.strptime(stamp, STAMP).strftime(STAMP) == stamp
                and canonical(data) == canonical(expected))
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
        return False


def git_probe(directory):
    with tempfile.TemporaryDirectory(dir=directory) as repo:
        def git(*args):
            return run("git", *args, cwd=repo)

        git("init", "--template=", "--initial-branch=probe-base")
        git("-c", "user.name=Capability Probe", "-c", "user.email=probe@example.invalid",
            "commit", "--allow-empty", "-m", "test: record disposable capability probe")
        git("branch", "probe-worker")
        ref = git("show-ref", "--verify", "--hash", "refs/heads/probe-worker")
        if not re.fullmatch("[0-9a-f]{40}|[0-9a-f]{64}", ref) or ref != git("rev-parse", "HEAD"):
            raise ValueError("unresolved probe branch")


def begin(path, challenges, challenge):
    # Refuse state roots nested inside a checkout, even if configured explicitly.
    if any(os.path.lexists(parent / ".git") for parent in path.parents):
        raise OSError("project state root")
    path.parent.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    private(path.parent, create=True)
    private(challenges, create=True)
    if path.is_dir() and not path.is_symlink():
        raise OSError("record blocked")
    with tempfile.TemporaryFile(dir=path.parent) as test:
        test.write(b"1")
        test.flush()
    cutoff = time.time() - 86400
    for entry in challenges.iterdir():
        if re.fullmatch(CHALLENGE, entry.name):
            try:
                info = entry.lstat()
                if stat.S_ISDIR(info.st_mode) and info.st_mtime < cutoff:
                    shutil.rmtree(entry)
            except FileNotFoundError:
                pass
    directory = challenges / secrets.token_hex(16)
    directory.mkdir(mode=0o700)
    try:
        try:
            git_probe(directory)
        except (OSError, ValueError, subprocess.SubprocessError):
            finish("rejected", 1, "git-probe-failed", capability="git", identity=challenge["identity"])
        publish(directory / "state", challenge)
    except BaseException:
        shutil.rmtree(directory)
        raise
    finish("started", challenge=directory.name, identity=challenge["identity"])


def transition(args, challenges, path, identity):
    directory = challenges / args.challenge
    try:
        private(path.parent)
        private(challenges)
        private(directory)
        state = read(directory / "state")
        expected = dict(identity=identity, probe_version=PROBE_VERSION, git="passed",
                        declared_digest=state["declared_digest"], capability=state["capability"])
        commitment = state.get("commitment")
        if commitment is not None:
            expected["commitment"] = commitment
        if (canonical(state) != canonical(expected) or state["capability"] not in CAPABILITIES
                or not re.fullmatch("[0-9a-f]{64}", state["declared_digest"])
                or commitment is not None and not re.fullmatch("[0-9a-f]{64}", commitment)):
            raise ValueError("invalid challenge")
    except (FileNotFoundError, ValueError, TypeError, KeyError, RecursionError):
        finish("rejected", 1, "challenge-unknown", capability=None, identity=identity)
    keep = False
    try:
        if args.action == "abort":
            capability = "agent-messaging" if commitment and args.reason == "worker-no-response" else "sub-agents"
            finish("aborted", 1, args.reason, capability=capability)
        if args.action == "commit":
            if commitment or not re.fullmatch("[0-9a-f]{64}", args.commitment):
                finish("rejected", 1, "commitment-invalid", capability="sub-agents")
            publish(directory / "state", dict(state, commitment=args.commitment))
            keep = True
            finish("committed")
        if not commitment:
            finish("rejected", 1, "commitment-missing", capability="agent-messaging", identity=identity)
        marker = sys.stdin.buffer.read(34)
        if not re.fullmatch(b"[a-f0-9]{32}\n?", marker) or digest(marker[:32].decode()) != commitment:
            finish("rejected", 1, "marker-mismatch", capability="agent-messaging", identity=identity)
        publish(path, dict(record(identity, state["declared_digest"]),
                           verified_at=datetime.now(timezone.utc).strftime(STAMP)))
        finish("qualified", source="probed", identity=identity, record=str(path))
    except OSError:
        finish("unavailable", 3, "store-unavailable", capability=state["capability"], identity=identity)
    finally:
        if not keep:
            shutil.rmtree(directory, ignore_errors=True)


def record(identity, declared_digest):
    return dict(identity=identity, schema_version=1, probe_version=PROBE_VERSION,
                declared_digest=declared_digest, capabilities=dict.fromkeys(CAPABILITIES, "passed"))


def main():
    args = arguments()
    if os.environ.get("ORCHESTRAIL_RUNTIME_REQUALIFICATION") == "off":
        finish("unavailable", 3, "requalification-disabled", capability=None)
    identity = runtime()
    mismatch = None
    if args.action in ("status", "begin"):
        declared_digest, mismatch = declaration(args.declaration, identity)
        if not mismatch:
            finish("qualified", source="declared", identity=identity)
    try:
        root = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state")
        if not root.is_absolute():
            raise OSError("relative state root")
        parent = root.resolve() / "orchestrail"
        if parent.is_symlink():
            raise OSError("unsafe state root")
        store = parent / "runtime-qualifications"
        path = store / (digest(canonical(identity)) + ".json")
        challenges = store / "challenges"
        if args.action == "status":
            if stored(path, record(identity, declared_digest)):
                finish("qualified", source="stored", identity=identity)
            finish("probe-required", capability=mismatch, identity=identity)
        if args.action == "begin":
            begin(path, challenges, dict(identity=identity, declared_digest=declared_digest,
                                         capability=mismatch, git="passed", probe_version=PROBE_VERSION))
        transition(args, challenges, path, identity)
    except (OSError, RuntimeError):
        finish("unavailable", 3, "store-unavailable", capability=mismatch, identity=identity)


if __name__ == "__main__":
    os.umask(0o077)
    main()
