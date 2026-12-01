#!/usr/bin/env python3
"""Observe a live test attempt and replay disposable reference evidence on request."""

from datetime import datetime
import json
import math
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time


BIN = Path(__file__).resolve().parent


def read_lines(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def git(*arguments: str) -> str:
    return subprocess.run(
        ["git", *arguments], check=True, capture_output=True, text=True,
    ).stdout


def git_identity() -> list[str]:
    fields = git("log", "-1", "--format=%s%n%an <%ae>%n%aI%n%cn <%ce>%n%cI").splitlines()
    for index in (2, 4):
        fields[index] = datetime.fromisoformat(fields[index]).isoformat()
    return fields


def observe(settings: dict, argv: list[str]) -> dict:
    sys.path.insert(0, settings["source_scripts"])
    from golden_cases import tree_digest

    workspace = Path.cwd()
    helper = Path(os.environ["ORCHESTRAIL_HOME"])
    log_root = Path(os.environ["ORCHESTRAIL_LOG_ROOT"])
    return {
        "argv": argv, "cwd": str(workspace), "env_names": sorted(os.environ),
        "ORCHESTRAIL_HOME": str(helper), "ORCHESTRAIL_LOG_ROOT": str(log_root),
        "pid": os.getpid(), "process_group": os.getpgrp(),
        "parent_group": os.getpgid(os.getppid()),
        "reservation": [entry["event"] for entry in read_lines(Path(settings["ledger"]))],
        "seed_commit": git("rev-parse", "HEAD").strip(),
        "seed_digest": tree_digest(workspace),
        "git_identity": git_identity(),
        "remotes": git("remote").splitlines(),
        "refs": git("for-each-ref", "--format=%(refname)").splitlines(),
        "helper_marker": (helper / "source.txt").read_text(encoding="utf-8"),
        "log_is_empty": log_root.is_dir() and not any(log_root.iterdir()),
    }


def copy_replay_file(source: str, target: str) -> str:
    destination = Path(target)
    if destination.is_file() and destination.read_bytes() == Path(source).read_bytes():
        return target
    return shutil.copy2(source, target)


def replay(reference: Path, script: dict) -> None:
    shutil.copytree(reference / "workspace", Path.cwd(), dirs_exist_ok=True, copy_function=copy_replay_file)
    log_root = Path(os.environ["ORCHESTRAIL_LOG_ROOT"])
    shutil.copytree(reference / "run-log", log_root, dirs_exist_ok=True)
    for name in script.get("write", []):
        path = Path(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("Additional accepted evidence.\n", encoding="utf-8")


def record_signals(script: dict) -> None:
    name = script.get("signal_file")
    ignore_sigterm = script.get("ignore_sigterm", False)
    if name is None and not ignore_sigterm:
        return
    if name is not None and (Path(name).name != name or name in ("", ".", "..")):
        raise ValueError("signal_file must name a file in the fixture workspace")

    def received(signum: int, _frame: object) -> None:
        if name is not None:
            with Path(name).open("a", encoding="utf-8") as stream:
                print(signal.Signals(signum).name, file=stream)
        if signum != signal.SIGTERM or not ignore_sigterm:
            sys.exit(128 + signum)

    for signum in (signal.SIGINT, signal.SIGTERM):
        signal.signal(signum, received)


def main() -> int:
    settings = json.loads((BIN / "attempt-fixture.json").read_text(encoding="utf-8"))
    argv = sys.argv[1:]
    if argv == ["--version"]:
        if settings.get("remove_executable"):
            (BIN / "claude").unlink()
        print(settings.get("version", "2.1.323"))
        return 0

    model = argv[argv.index("--model") + 1]
    script = settings.get("by_model", {}).get(model, settings.get("script", {}))
    delay = script.get("sleep_seconds", 0)
    if type(delay) not in (int, float) or delay < 0 or not math.isfinite(delay):
        raise ValueError("sleep_seconds must be finite and nonnegative")
    record_signals(script)
    with (BIN / "calls.jsonl").open("a", encoding="utf-8") as stream:
        print(json.dumps(observe(settings, argv), sort_keys=True), file=stream)
    if "rendezvous" in settings:
        entered, release = map(Path, settings["rendezvous"])
        entered.write_bytes(b"1")
        with release.open("rb") as stream:
            stream.read(1)

    if "reference" in script:
        replay(Path(script["reference"]), script)
    if delay:
        time.sleep(delay)
    if "result" in script:
        print(json.dumps(script["result"]))
    return script.get("exit_code", 0)


if __name__ == "__main__":
    sys.exit(main())
