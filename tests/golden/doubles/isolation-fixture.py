#!/usr/bin/env python3
"""Record offline commands and simulate denied probe operations in the test process."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import sys
from typing import Any


BIN = Path(__file__).resolve().parent


def record(settings: dict[str, Any], channel: str, data: dict[str, Any]) -> None:
    path = Path(settings["observations"]) / (channel + ".jsonl")
    with path.open("a", encoding="utf-8") as stream:
        print(json.dumps(data, sort_keys=True), file=stream)


def file_hashes(root: Path) -> dict[str, str]:
    return {
        str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in root.rglob("*") if path.is_file()
    }


def observe_adapter(settings: dict[str, Any], argv: list[str]) -> None:
    entry: dict[str, Any] = {"argv": argv}
    if argv != ["--version"] and settings.get("hash_files"):
        workspace = Path.cwd()
        helper = Path(os.environ["ORCHESTRAIL_HOME"])
        entry.update(workspace=file_hashes(workspace), helper=file_hashes(helper),
                     helper_entries=sorted(path.name for path in helper.iterdir()))
    record(settings, "adapter", entry)
    recorder = str(BIN / "attempt-recorder")
    os.execv(recorder, [recorder, *argv])


def simulate_probe(settings: dict[str, Any], script: str, arguments: list[str]) -> None:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--read", nargs="+", action="extend", default=[])
    parser.add_argument("--connect", nargs="+", action="extend", default=[])
    targets = parser.parse_args(arguments)
    if "malformed" in settings:
        print(settings["malformed"])
        return

    reads = {os.path.abspath(path) for path in targets.read}
    connections = set(targets.connect)

    def observe_operation(event: str, args: tuple[Any, ...]) -> None:
        if event in {"open", "os.listdir", "os.scandir"} and isinstance(args[0], (str, bytes, Path)):
            path = os.path.abspath(os.fsdecode(args[0]))
            if path in reads:
                allowed = path == settings.get("allow_read")
                record(settings, "operations", {"read": path, "allowed": allowed})
                if not allowed:
                    raise PermissionError("fixture denied the probe read")
        if event == "socket.connect":
            host, port, *_ = args[1]
            target = f"{host}:{port}"
            allowed = target in connections and target == settings.get("allow_connection")
            record(settings, "operations", {"connect": target, "allowed": allowed})
            if not allowed:
                raise PermissionError("fixture denied the probe connection")

    sys.addaudithook(observe_operation)
    sys.argv = [script, *arguments]
    runpy.run_path(script, run_name="__main__")


def main() -> int:
    settings = json.loads((BIN / "isolation-fixture.json").read_text(encoding="utf-8"))
    argv = sys.argv[1:]
    if Path(sys.argv[0]).name == "claude":
        observe_adapter(settings, argv)
        return 1

    workspace = Path.cwd()
    record(settings, "prefix", {"argv": argv, "cwd": str(workspace)})
    for index, argument in enumerate(argv):
        if Path(argument).name == "golden_probe.py":
            simulate_probe(settings, argument, argv[index + 1:])
            return 0
    if workspace.is_relative_to(Path(settings["artifact_root"])):
        print("fixture prefix denied a command inside the protected artifact tree", file=sys.stderr)
        return 1
    os.execvpe(argv[0], argv, os.environ)
    return 1


if __name__ == "__main__":
    sys.exit(main())
