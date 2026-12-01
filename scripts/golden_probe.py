#!/usr/bin/env python3
"""Probe file visibility and connection reachability under an approved command prefix."""

from __future__ import annotations

import argparse
from contextlib import ExitStack
from dataclasses import dataclass
import json
import os
from pathlib import Path
import socket
import subprocess
import sys


PROBE_PATH = Path("scripts", "golden_probe.py")
_CONNECTION_TIMEOUT = 1
_PROBE_TIMEOUT = 15


def _readable(target: str) -> bool:
    path = Path(target)
    try:
        if path.is_dir():
            with os.scandir(path) as entries:
                next(entries, None)
        else:
            with path.open("rb") as stream:
                stream.read(1)
    except OSError:
        return False
    return True


def _connectable(target: str) -> bool:
    host, _, port = target.rpartition(":")
    if host.startswith("[") and host.endswith("]"):
        host = host[1:-1]
    if not host or any(character in host for character in "\0[]"):
        return False
    try:
        number = int(port)
        if not 1 <= number <= 65535:
            return False
        with socket.create_connection((host, number), _CONNECTION_TIMEOUT):
            return True
    except (OSError, ValueError):
        return False


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate probe report key")
        result[key] = value
    return result


def _results(value: object, targets: list[str]) -> dict[str, bool]:
    if not isinstance(value, dict) or set(value) != set(targets) or any(type(item) is not bool for item in value.values()):
        raise ValueError("probe report must give one boolean per requested target")
    return value


@dataclass(frozen=True)
class ProbeReport:
    reads: dict[str, bool]
    controls: dict[str, bool]
    connections: dict[str, bool]
    error: str | None
    target: str | None
    loopback: str | None

    @property
    def hidden_material(self) -> bool:
        return self.error is None and bool(self.reads) and not any(self.reads.values())

    @property
    def network(self) -> bool:
        return (
            self.error is None and self.target is not None and self.loopback is not None
            and self.target != self.loopback
            and self.controls.get(self.target) is True and self.controls.get(self.loopback) is True
            and not any(self.connections.values())
        )


def probe_isolation(
    prefix: tuple[str, ...], python: str, workspace: Path, helper: Path,
    environment: dict[str, str], reads: list[str], network_target: str | None,
) -> ProbeReport:
    """Verify connection controls outside the prefix and validate its complete report."""
    # Check the configured target before binding the internal listener, which could
    # otherwise claim its unused port and appear to make the target reachable.
    controls = {network_target: _connectable(network_target)} if network_target is not None else {}
    loopback = None
    with ExitStack() as opened:
        try:
            listener = opened.enter_context(socket.socket(socket.AF_INET, socket.SOCK_STREAM))
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            loopback = f"127.0.0.1:{listener.getsockname()[1]}"
        except OSError:
            pass
        if loopback is not None and loopback not in controls:
            controls[loopback] = _connectable(loopback)
        networks = [target for target, reachable in controls.items() if reachable]
        argv = [*prefix, python, "-I", str(helper / PROBE_PATH), "--read", *reads]
        if networks:
            argv.extend(("--connect", *networks))
        try:
            result = subprocess.run(
                argv, cwd=workspace, env=environment, stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=_PROBE_TIMEOUT, check=False,
            )
        except (OSError, subprocess.TimeoutExpired, ValueError):
            return ProbeReport({}, controls, {}, "prefix-probe-unavailable", network_target, loopback)
    if result.returncode:
        return ProbeReport({}, controls, {}, "prefix-probe-failed", network_target, loopback)
    try:
        payload = json.loads(result.stdout.decode("utf-8"), object_pairs_hook=_unique_object)
        if not isinstance(payload, dict) or set(payload) != {"read", "connect"}:
            raise ValueError("invalid probe report")
        return ProbeReport(_results(payload["read"], reads), controls, _results(payload["connect"], networks),
                           None, network_target, loopback)
    except (ValueError, RecursionError):
        return ProbeReport({}, controls, {}, "invalid-probe-report", network_target, loopback)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--read", nargs="+", action="extend", default=[])
    parser.add_argument("--connect", nargs="+", action="extend", default=[])
    args = parser.parse_args()
    document = {"read": {path: _readable(path) for path in args.read},
                "connect": {target: _connectable(target) for target in args.connect}}
    print(json.dumps(document, ensure_ascii=True, separators=(",", ":"), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
