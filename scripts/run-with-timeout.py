"""Run a command with a time bound, without GNU timeout.

Usage: python3 -I scripts/run-with-timeout.py <seconds> <command> [<argument>...]

<seconds> is a positive decimal number such as 2 or 0.5. The command starts in a new
session, so it leads its own process group. When the bound expires, SIGKILL goes to that
whole process group, the child is reaped and the helper exits 124. The child inherits the
standard streams but has no controlling terminal in its new session. Interactive reads
can fail. Supply input through a pipe or file. This helper is only for validator tests.

Exit codes: the child's status; 128+N when the child was killed by signal N; 124 when the
bound expired; 2 for a malformed bound or a missing command; 126 when the command cannot
be executed and 127 when it is not found. When the helper itself receives SIGHUP, SIGINT
or SIGTERM, it kills the process group and exits 128+N for that signal.
"""
from __future__ import annotations

import os
import re
import signal
import subprocess
import sys
from types import FrameType

EXPIRED_STATUS = 124
USAGE_STATUS = 2
BOUND = re.compile(r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)")
FORWARDED_SIGNALS = (signal.SIGHUP, signal.SIGINT, signal.SIGTERM)


def parse_bound(text: str) -> float | None:
    if not BOUND.fullmatch(text):
        return None
    seconds = float(text)
    return seconds if seconds > 0 else None


def kill_group(process: subprocess.Popen[bytes]) -> None:
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    process.wait()


def child_status(returncode: int) -> int:
    return 128 - returncode if returncode < 0 else returncode


def install_forwarding(process: subprocess.Popen[bytes]) -> None:
    def stop(number: int, frame: FrameType | None) -> None:
        kill_group(process)
        os._exit(128 + number)

    for number in FORWARDED_SIGNALS:
        signal.signal(number, stop)


def start(command: list[str]) -> subprocess.Popen[bytes] | int:
    try:
        return subprocess.Popen(command, start_new_session=True)
    except FileNotFoundError:
        print(f"run-with-timeout: command not found: {command[0]}", file=sys.stderr)
        return 127
    except OSError as error:
        print(f"run-with-timeout: cannot execute {command[0]}: {error.strerror}", file=sys.stderr)
        return 126


def main(argv: list[str]) -> int:
    seconds = parse_bound(argv[0]) if argv else None
    if seconds is None or len(argv) < 2:
        print("usage: run-with-timeout.py <positive seconds> <command> [<argument>...]", file=sys.stderr)
        return USAGE_STATUS
    process = start(argv[1:])
    if isinstance(process, int):
        return process
    install_forwarding(process)
    try:
        return child_status(process.wait(timeout=seconds))
    except subprocess.TimeoutExpired:
        kill_group(process)
        return EXPIRED_STATUS


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
